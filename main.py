#!/usr/bin/env python3

import os
import re
import time
import uuid
import math
import json
import yaml
import unicodedata
import random
import urllib
import asyncio
import tornado
import datetime
import mysql.connector as mysql

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

_creds_cache = None

def _load_creds():
    """Read creds.yaml once (next to main.py). Fails loudly if it is missing or incomplete."""
    global _creds_cache
    if _creds_cache is None:
        with open(os.path.join(BASE_DIR, "creds.yaml"), 'r') as stream:
            data = yaml.safe_load(stream)
        for key in ("cookiesecret", "user", "password","loginsecret"):
            if key not in data:
                raise KeyError("creds.yaml is missing required key: %s" % key)
        _creds_cache = data
    return _creds_cache

def load_cookie_creds():
    return _load_creds()["cookiesecret"]

def load_mysql_creds():
    creds = _load_creds()
    return creds["user"], creds["password"]

def cookies_secure():
    # Optional key in creds.yaml: "securecookies: true" once the site is served over HTTPS.
    return bool(_load_creds().get("securecookies", False))

# Player names are always rendered as text by the front end, but are also restricted here
# as defence in depth.
MAX_NAME_LENGTH = 40
FORBIDDEN_NAME_CHARS = re.compile(r'[<>&"\x00-\x1f\x7f]')

def clean_name(raw):
    """Normalise a player name and return it, or None if it is not acceptable.
    Rejects invisible / formatting characters (zero-width spaces, right-to-left overrides, ...) which
    would let two players have names that look identical on the scoreboard."""
    name = unicodedata.normalize("NFKC", raw).strip()
    name = re.sub(r"\s+", " ", name)
    if name == "" or len(name) > MAX_NAME_LENGTH or FORBIDDEN_NAME_CHARS.search(name):
        return None
    if any(unicodedata.category(ch) in ("Cc", "Cf", "Co", "Cs", "Cn", "Zl", "Zp") for ch in name):
        return None
    return name

# The scoring UI offers -100..100; the server enforces the same range.
MAX_SCORE_ADJUSTMENT = 100

# Minimum gap between two day rollovers, to stop a double click rolling the day twice.
# Override with "rollovercooldown: <seconds>" in creds.yaml (0 disables it, e.g. for rehearsals).
DEFAULT_ROLLOVER_COOLDOWN_SECONDS = 15
_last_rollover = None

def rollover_cooldown():
    return float(_load_creds().get("rollovercooldown", DEFAULT_ROLLOVER_COOLDOWN_SECONDS))

def make_app():
    cookiesecret = load_cookie_creds()
    settings = {
            "login_url": "/",
            "cookie_secret": cookiesecret,
            "template_path": os.path.join(BASE_DIR,"templates"),
            }
    return tornado.web.Application([
        (r"/(favicon\.ico)",tornado.web.StaticFileHandler,{"path": os.path.join(BASE_DIR,"static","images"), "default_filename": "favicon.ico"}),
        (r"/", ScoreboardHandler),
        (r"/login", LoginHandler),
        (r"/loginlink", LoginLinkPageHandler),
        (r"/loginstring", LoginStringHandler),
        (r"/scoreboard", ScoreboardHandler),
        (r"/schedule", SchedulePageHandler),
        (r"/timeline", ScheduleHandler),
        (r"/activities", ActivitiesHandler),
        (r"/scores", ScoresHandler),
        (r"/scores/([0-9]+)", ScoresHandler),
        (r"/banishable", BanishableHandler),
        (r"/murderable", MurderableHandler),
        (r"/scoring", ScoringHandler),
        (r"/manage", ManagePageHandler),
        (r"/dayadmin", DayAdminPageHandler),
        (r"/days", DayAdminHandler),
        (r"/user", UserPageHandler),
        (r"/users", UsersHandler),
        (r"/messageoftheday", MessagesHandler),
        (r"/whoami", WhoAmIHandler),
        (r"/users/([0-9]+)", UsersHandler),
        (r"/action/([0-9]+)", ActionHandler),
        (r"/majoraction", MajorActionHandler),
#        (r"/thresholds", ThresholdHandler),
#        (r"/votingtime", VotingTimeHandler),
        (r"/banishpage", BanishPageHandler),
        (r"/banish/([0-9]+)", BanishHandler),
        (r"/murderpage", MurderPageHandler),
        (r"/murder/([0-9]+)", MurderHandler),
        (r"/recruit/([0-9]+)", RecruitHandler),
        (r"/rules", RulesHandler),
        (r"/perks", PerksPageHandler),
        (r"/perkslist", PerksHandler),
        (r"/userperks", UserPerksHandler),
        (r"/userperks/([0-9]+)", UserPerksHandler),
        (r'/(.*\..*)', tornado.web.StaticFileHandler, {'path': os.path.join(BASE_DIR, "static")}),
        ],
        **settings)

def get_count_thresholds():
    user,password = load_mysql_creds()
    conn = mysql.connect(host="localhost", user=user, password=password, database="scouts")
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM christmasawake2026")
    res = cursor.fetchall()
    totalentries = len(res)
    
    user,password = load_mysql_creds()
    conn = mysql.connect(host="localhost", user=user, password=password, database="scouts")
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM christmasawake2026 WHERE role='traitor'")
    res = cursor.fetchall()
    traitorentries = len(res)
    
    # Never below 1: with no traitors a threshold of 0 would be met by every player.
    murderthreshold = max(1, min(traitorentries,2))
    recruitthreshold = max(1, min(traitorentries,2))
    # Never below 1: with fewer than 5 players a threshold of 0 would be met by every player.
    banishthreshold = max(1, math.ceil(1/5 * totalentries))

    return {"murderthreshold": murderthreshold, "recruitthreshold": recruitthreshold, "banishthreshold": banishthreshold}

def get_scores():
    return {"murdered": -150,
            "banished": -150,
            "murder": 50,
            "banish": 0,
            "recruit": 50
            }

def add_pending_points(cursor, player_id, score):
    """Add points to a player's pending score. Players who are dead earn reduced points."""
    cursor.execute("UPDATE christmasawake2026 SET pendingpoints = pendingpoints + (%s * (1 - (0.25 * deadcount))) WHERE id=%s and deadcount>0",(score,player_id))
    cursor.execute("UPDATE christmasawake2026 SET pendingpoints = pendingpoints + %s WHERE id=%s and deadcount<=0",(score,player_id))

# Only these two column names are ever formatted into SQL below.
VOTE_COLUMNS = ("murdervotes", "banishvotes")
VOTES_USED_MESSAGE = "You have used all your votes for today"

def spend_vote(cursor, name, uid, votes_column):
    """Atomically use up one vote. Returns True only if the player actually had one."""
    assert votes_column in VOTE_COLUMNS
    cursor.execute("UPDATE christmasawake2026 SET {0} = {0} - 1 WHERE name=%s AND uid=%s AND {0} > 0".format(votes_column),(name,uid))
    return cursor.rowcount == 1

def find_vote_target(cursor, target_id, extra_condition=""):
    """The target must exist and be alive; extra_condition is always a literal from this file."""
    cursor.execute("SELECT id,name FROM christmasawake2026 WHERE id=%s AND deadcount <= 0 " + extra_condition,(target_id,))
    return cursor.fetchone()

class PageHandler(tornado.web.RequestHandler):
    @property
    def roles_hidden(self):
        # Ok, so logically this is inverted, it's stored elsewhere as revealed but here I use it as hidden. It's fine...
        user,password = load_mysql_creds()
        conn = mysql.connect(host="localhost", user=user, password=password, database="scouts")
        cursor = conn.cursor()
        cursor.execute("SELECT rolesrevealed from christmasawake2026_admin WHERE active=1")
        res = cursor.fetchone()
        if res == None:
            res = (0,)
        if res[0] == 1:
            return False
        return True

    @property
    def is_traitor(self):
        user_cookie = self.get_signed_cookie("user")
        uuid_cookie = self.get_signed_cookie("uuid")
        if not user_cookie or not uuid_cookie:
            return False
        user,password = load_mysql_creds()
        conn = mysql.connect(host="localhost", user=user, password=password, database="scouts")
        cursor = conn.cursor()
        cursor.execute("SELECT name,uid FROM christmasawake2026 WHERE role='traitor' AND name=%s AND uid=%s",(user_cookie.decode("utf-8"), uuid_cookie.decode("utf-8")))
        if len(cursor.fetchall()) == 1:
            return True
        return False

    @property
    def is_admin(self):
        user_cookie = self.get_signed_cookie("user")
        uuid_cookie = self.get_signed_cookie("uuid")
        if not user_cookie or not uuid_cookie:
            return False
        user,password = load_mysql_creds()
        conn = mysql.connect(host="localhost", user=user, password=password, database="scouts")
        cursor = conn.cursor()
        cursor.execute("SELECT name,uid FROM christmasawake2026 WHERE admin=TRUE AND name=%s AND uid=%s",(user_cookie.decode("utf-8"), uuid_cookie.decode("utf-8")))
        if len(cursor.fetchall()) == 1:
            return True
        return False

    @property
    def is_scorer(self):
        user_cookie = self.get_signed_cookie("user")
        uuid_cookie = self.get_signed_cookie("uuid")
        if not user_cookie or not uuid_cookie:
            return False
        user,password = load_mysql_creds()
        conn = mysql.connect(host="localhost", user=user, password=password, database="scouts")
        cursor = conn.cursor()
        cursor.execute("SELECT name,uid FROM christmasawake2026 WHERE (scorer=TRUE or admin=TRUE) AND name=%s AND uid=%s",(user_cookie.decode("utf-8"), uuid_cookie.decode("utf-8")))
        if len(cursor.fetchall()) == 1:
            return True
        return False

    @property
    def game_active(self):
        user,password = load_mysql_creds()
        conn = mysql.connect(host="localhost", user=user, password=password, database="scouts")
        cursor = conn.cursor()
        cursor.execute("SELECT gameactive FROM christmasawake2026_admin WHERE (activerow='CURRENT')")
        res = cursor.fetchall()
        if len(res) != 1:
            return False
        if res[0][0] == 1:
            return True
        return False

    @property
    def is_logged_in(self):
        return self.get_signed_cookie("uuid") and self.get_signed_cookie("user")

    def player_creds(self):
        """(name, uid) from the signed cookies, or (None, None) if not logged in."""
        user_cookie = self.get_signed_cookie("user")
        uuid_cookie = self.get_signed_cookie("uuid")
        if not user_cookie or not uuid_cookie:
            return None, None
        return user_cookie.decode("utf-8"), uuid_cookie.decode("utf-8")

    def json_body(self):
        """Parsed JSON request body as a dict. Raises HTTPError(400) if it is not valid."""
        try:
            body = tornado.escape.json_decode(self.request.body)
        except ValueError:
            raise tornado.web.HTTPError(400, reason="Body must be valid JSON")
        if not isinstance(body, dict):
            raise tornado.web.HTTPError(400, reason="Body must be a JSON object")
        return body

    def int_field(self, body, key):
        try:
            return int(body[key])
        except (KeyError, TypeError, ValueError):
            raise tornado.web.HTTPError(400, reason="Field '%s' must be an integer" % key)

    def get_template_namespace(self):
        namespace = super().get_template_namespace()
        namespace["roles_hidden"] = self.roles_hidden
        namespace["is_traitor"] = self.is_traitor
        namespace["is_logged_in"] = self.is_logged_in
        namespace["is_admin"] = self.is_admin
        namespace["is_scorer"] = self.is_scorer
        return namespace

class BaseHandler(PageHandler):
    def get_current_user(self):
        return self.is_logged_in

class AdminHandler(PageHandler):
    def get_current_user(self):
        if not self.is_logged_in:
            return False
        return self.is_admin

class TraitorHandler(PageHandler):
    def get_current_user(self):
        if not self.is_logged_in:
            return False
        return self.is_traitor

class IndexHandler(BaseHandler):
    def get(self):
        self.render("index.html")

class LoginHandler(BaseHandler):
    def link_is_valid(self, token):
        """True if token is a login link token we signed that has not expired yet."""
        if not token:
            return False
        value = tornado.web.decode_signed_value(
            secret=_load_creds()["loginsecret"],
            name="valid_until",
            value=token,
            max_age_days=1,
        )
        if value is None:
            return False
        try:
            return datetime.datetime.fromtimestamp(float(value)) >= datetime.datetime.now()
        except ValueError:
            return False

    def get(self, creds=None):
        if self.is_logged_in:
            self.redirect("/user")
            return
        token = self.get_argument("v", default="")
        if token and not self.link_is_valid(token):
            self.render("login.html", name_in_use=False, error="That link is no longer valid. Please scan the QR code again.", valid_timestamp="")
            return
        self.render("login.html", name_in_use=False, error="", valid_timestamp=token)

    def post(self):
        token = self.get_argument("authenticator", default="")
        if not self.link_is_valid(token):
            self.render("login.html", name_in_use=False, error="That link is no longer valid. Please scan the QR code again.", valid_timestamp="")
            return
        # From here on a problem with the name re-shows the form, keeping the (still valid) link token.
        name = clean_name(self.get_argument("name", default=""))
        if name is None:
            self.render("login.html", name_in_use=False,
                        error="Please enter a name of up to %d characters, without < > & or \" or invisible characters" % MAX_NAME_LENGTH,
                        valid_timestamp=token)
            return
        uuid_str = str(uuid.uuid4())
        role = random.choices(["faithful","traitor"], weights=[86,14])[0]
        if self.get_argument("not-traitor", default=None) == "not-traitor":
            role = "faithful"
        user,password = load_mysql_creds()
        conn = mysql.connect(host="localhost", user=user, password=password, database="scouts")
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM christmasawake2026 WHERE name=%s",(name,))
        res = cursor.fetchall()
        if len(res) > 0:
            self.render("login.html", name_in_use=True, error="", valid_timestamp=token)
            return
        cursor.execute("INSERT INTO christmasawake2026 (name,uid,role) VALUES (%s,%s,%s) ON DUPLICATE KEY UPDATE name = VALUES(name)",(name,uuid_str, role))
        conn.commit()
        cookie_opts = {"httponly": True, "samesite": "Lax", "secure": cookies_secure()}
        self.set_signed_cookie("user", name, **cookie_opts)
        self.set_signed_cookie("uuid", uuid_str, **cookie_opts)
        self.redirect("/user")

class LoginLinkPageHandler(AdminHandler):
    @tornado.web.authenticated
    def get(self, creds=None):
        self.render("loginlink.html")

class LoginStringHandler(AdminHandler):
    @tornado.web.authenticated
    def get(self, creds=None):
        ret = self.request.protocol + "://" + self.request.host + "/login?"
        ret = ret + urllib.parse.urlencode({"v": tornado.web.create_signed_value(
            secret=_load_creds()["loginsecret"], 
            name="valid_until", 
            value=str((datetime.datetime.now() + datetime.timedelta(0,120)).timestamp()),
        ).decode("utf-8")})
        self.write(ret)

class ScorerHandler(BaseHandler):
    def get_current_user(self):
        if not self.is_logged_in:
            return False
        return self.is_scorer

class ScoresHandler(ScorerHandler):
    def get(self, slug=None):
        if slug is not None:
            raise tornado.web.HTTPError(405)
        user,password = load_mysql_creds()
        conn = mysql.connect(host="localhost", user=user, password=password, database="scouts")
        cursor = conn.cursor()
        cursor.execute("SELECT id,name,score,votedtobanish,shieldcount,status FROM christmasawake2026 ORDER BY score DESC")
        res = cursor.fetchall()
        keys = ["id", "name", "score", "banished", "shielded", "status"]
        data = [dict(zip(keys, row)) for row in res]
        self.write(json.dumps(data))

    @tornado.web.authenticated
    def patch(self, slug):
        score = self.int_field(self.json_body(), "score")
        if not -MAX_SCORE_ADJUSTMENT <= score <= MAX_SCORE_ADJUSTMENT:
            self.set_status(400)
            self.write("Score must be between -%d and %d" % (MAX_SCORE_ADJUSTMENT, MAX_SCORE_ADJUSTMENT))
            return
        user,password = load_mysql_creds()
        conn = mysql.connect(host="localhost", user=user, password=password, database="scouts")
        cursor = conn.cursor()
        add_pending_points(cursor, slug, score)
        conn.commit()
        self.write("{}")
        return

class BanishableHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        user,password = load_mysql_creds()
        conn = mysql.connect(host="localhost", user=user, password=password, database="scouts")
        cursor = conn.cursor()
        cursor.execute("SELECT id,name FROM christmasawake2026 WHERE deadcount <= 0")
        res = cursor.fetchall()
        keys = ["id", "name"]
        data = [dict(zip(keys, row)) for row in res]
        self.write(json.dumps(data))

class MurderableHandler(TraitorHandler):
    @tornado.web.authenticated
    def get(self):
        user,password = load_mysql_creds()
        conn = mysql.connect(host="localhost", user=user, password=password, database="scouts")
        cursor = conn.cursor()
        cursor.execute("SELECT id,name FROM christmasawake2026 WHERE deadcount <= 0 and role != 'traitor'")
        res = cursor.fetchall()
        keys = ["id", "name"]
        data = [dict(zip(keys, row)) for row in res]
        self.write(json.dumps(data))

class ScoreboardHandler(BaseHandler):
    def get(self):
        self.render("scoreboard.html")

class SchedulePageHandler(BaseHandler):
    def get(self):
        self.render("schedule.html")

def datetime_serializer(obj):
    if isinstance(obj, datetime.datetime):
        return obj.strftime("%H:%M")
    return str(obj)

class ScheduleHandler(BaseHandler):
    def get(self):
        user,password = load_mysql_creds()
        conn = mysql.connect(host="localhost", user=user, password=password, database="scouts")
        cursor = conn.cursor()
        cursor.execute("SELECT id,start,end,activityid FROM christmasawake2026_schedule ORDER BY start ASC")
        schedule_res = cursor.fetchall()
        cursor.execute("SELECT activityid,name FROM christmasawake2026_activities")
        activities_res = dict(cursor.fetchall())
        activities_res[None] = ""
        res = []
        for slot in schedule_res:
            if slot[3] in activities_res:
                res.append(slot + (activities_res[slot[3]],))
            else:
                res.append(slot + (None,))
        keys = ["id", "start", "end", "activityid", "activityname"]
        data = [dict(zip(keys, row)) for row in res]
        self.write(json.dumps(data, default=datetime_serializer))

class ActivitiesHandler(BaseHandler):
    def get(self):
        user,password = load_mysql_creds()
        conn = mysql.connect(host="localhost", user=user, password=password, database="scouts")
        cursor = conn.cursor()
        cursor.execute("SELECT activityid,name,slotid FROM christmasawake2026_activities")
        res = cursor.fetchall()
        keys = ["activityid", "activityname", "slotid"]
        data = [dict(zip(keys, row)) for row in res]
        self.write(json.dumps(data))

class UsersHandler(AdminHandler):
    @tornado.web.authenticated
    def get(self, slug=None):
        if slug is not None:
            raise tornado.web.HTTPError(405)
        user,password = load_mysql_creds()
        conn = mysql.connect(host="localhost", user=user, password=password, database="scouts")
        cursor = conn.cursor()
        cursor.execute("SELECT id,name,role FROM christmasawake2026")
        res = cursor.fetchall()
        keys = ["id", "name", "role"]
        data = [dict(zip(keys, row)) for row in res]
        self.write(json.dumps(data))

    @tornado.web.authenticated
    def patch(self, slug):
        role = tornado.escape.json_decode(self.request.body)["role"]
        match(role):
            case "traitor":
                pass
            case "faithful":
                pass
            case _:
                self.set_status(400)
                self.write("Role unknown")
                return
        user,password = load_mysql_creds()
        conn = mysql.connect(host="localhost", user=user, password=password, database="scouts")
        cursor = conn.cursor()
        cursor.execute("UPDATE christmasawake2026 SET role=%s WHERE id=%s",(role,slug))
        conn.commit()
        self.write("{}")

class UserPerksHandler(ScorerHandler):
    @tornado.web.authenticated
    def get(self, slug=None):
        if slug is not None:
            raise tornado.web.HTTPError(405)
        user,password = load_mysql_creds()
        conn = mysql.connect(host="localhost", user=user, password=password, database="scouts")
        cursor = conn.cursor()
        cursor.execute("SELECT id,name,purchasedperks FROM christmasawake2026")
        res = []
        for row_id, row_name, raw_items in cursor.fetchall():
            parsed_list = json.loads(raw_items) if raw_items else []
            res.append((row_id,row_name,parsed_list))
        keys = ["id", "name", "perks"]
        data = [dict(zip(keys, row)) for row in res]
        self.write(json.dumps(data))

    @tornado.web.authenticated
    def patch(self, slug):
        perk = str(tornado.escape.json_decode(self.request.body)["perk"])
        user,password = load_mysql_creds()
        conn = mysql.connect(host="localhost", user=user, password=password, database="scouts")
        cursor = conn.cursor()
        cursor.execute("UPDATE christmasawake2026 SET purchasedperks = JSON_REMOVE(purchasedperks,JSON_UNQUOTE(JSON_SEARCH(purchasedperks, 'one', %s))) WHERE JSON_SEARCH(purchasedperks, 'one', %s) IS NOT NULL AND id=%s", (perk, perk, slug))
        conn.commit()
        if perk == "GiveShield":
            cursor.execute("UPDATE christmasawake2026 SET shieldcount = 3 WHERE id=%s", (slug,))
            conn.commit()
        self.write("{}")
        return

class MessagesHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        message = ""
        heading = ""
        names = []
        if self.roles_hidden:
            message = "No message right now"
        else:
            user,password = load_mysql_creds()
            conn = mysql.connect(host="localhost", user=user, password=password, database="scouts")
            cursor = conn.cursor()
            if self.is_traitor:
                cursor.execute("SELECT traitorsmessage FROM christmasawake2026_admin WHERE active=1")
                res = cursor.fetchone()
                message = res[0] if res else ""
                cursor.execute("SELECT name FROM christmasawake2026 WHERE role='traitor'")
                names = [row[0] for row in cursor.fetchall()]
                random.shuffle(names)
                heading = "Your fellow traitors are:"
            else:
                cursor.execute("SELECT faithfulmessage FROM christmasawake2026_admin WHERE active=1")
                res = cursor.fetchone()
                message = res[0] if res else ""
                cursor.execute("SELECT name FROM christmasawake2026")
                everyone = [row[0] for row in cursor.fetchall()]
                names = random.sample(everyone, k=min(len(everyone), random.randrange(1,5)))
                heading = "Some other people playing the game are:"
        self.write({"message": message, "heading": heading, "names": names})

class ActionHandler(AdminHandler):
    @tornado.web.authenticated
    def patch(self, slug):
        body = self.json_body()
        action = body.get("action")
        user,password = load_mysql_creds()
        conn = mysql.connect(host="localhost", user=user, password=password, database="scouts")
        cursor = conn.cursor()
        match(action):
            case "murder":
                cursor.execute("UPDATE christmasawake2026 SET murdercount = murdercount + 1 WHERE id=%s",(slug,))
            case "recruit":
                cursor.execute("UPDATE christmasawake2026 SET recruitcount = recruitcount + 1 WHERE id=%s",(slug,))
            case "banish":
                cursor.execute("UPDATE christmasawake2026 SET banishcount = banishcount + 1 WHERE id=%s",(slug,))
            case "clearshield":
                cursor.execute("UPDATE christmasawake2026 SET shieldcount = 0 WHERE id=%s",(slug,))
            case "score":
                score = self.int_field(body, "score")
                if not -MAX_SCORE_ADJUSTMENT <= score <= MAX_SCORE_ADJUSTMENT:
                    self.set_status(400)
                    self.write("Score must be between -%d and %d" % (MAX_SCORE_ADJUSTMENT, MAX_SCORE_ADJUSTMENT))
                    return
                add_pending_points(cursor, slug, score)
            case _:
                self.set_status(400)
                self.write("Action unknown {}".format(action))
                return
        conn.commit()
        self.write("{}")

class MajorActionHandler(AdminHandler):
    @tornado.web.authenticated
    def put(self):
        global _last_rollover
        action = self.json_body().get("action")
        # Although only 1 action is currently supported, keep the option for multiple of them open for future features
        permitted_actions = ["dayturnover",]
        if action not in permitted_actions:
            self.set_status(400)
            self.write("Action unknown")
            return

        # Guard against a double click rolling the day twice.
        now = time.monotonic()
        cooldown = rollover_cooldown()
        if _last_rollover is not None and now - _last_rollover < cooldown:
            self.set_status(429)
            self.write("The day was only just rolled. Wait %d seconds before rolling it again." % cooldown)
            return

        user,password = load_mysql_creds()
        conn = mysql.connect(host="localhost", user=user, password=password, database="scouts")
        cursor = conn.cursor()
        match(action):
            case "dayturnover":
                try:
                    # Refuse to start if the day table is not in a state the rollover can handle.
                    cursor.execute("SELECT id FROM christmasawake2026_admin WHERE next = 1")
                    if cursor.fetchone() is None:
                        self.set_status(409)
                        self.write("No day is marked as 'next' in the day table, so there is nothing to roll to. Nothing was changed.")
                        return

                    # Everything below is one transaction: either the whole day rolls or nothing changes.
                    cursor.execute("SELECT id,role,name,score,murdercount,recruitcount,banishcount,shieldcount FROM christmasawake2026 ORDER BY banishcount DESC")
                    res = cursor.fetchall()
                    keys = ["id","role","name","score","murdercount","recruitcount","banishcount", "shieldcount"]
                    data = [dict(zip(keys, row)) for row in res]
                    thresholds = get_count_thresholds()
                    banishedcount = 0
                    maxbanishable = 2
                    scores = get_scores()
                    cursor.execute("UPDATE christmasawake2026 SET role = 'faithful',murdervotes=0 WHERE deadcount>0")
                    cursor.execute("UPDATE christmasawake2026 SET deadcount = deadcount - 1 WHERE deadcount>0")
                    cursor.execute("UPDATE christmasawake2026 SET deadcount = 0,status='' WHERE deadcount<=0")
                    cursor.execute("UPDATE christmasawake2026 SET shieldcount = shieldcount - 1")
                    cursor.execute("UPDATE christmasawake2026 SET shieldcount = 0 WHERE shieldcount<0")
                    for user in data:
                        if user["murdercount"] > 0 and user["shieldcount"] <= 0:
                            if user["murdercount"] >= thresholds["murderthreshold"]:
                                cursor.execute("UPDATE christmasawake2026 SET pendingpoints = pendingpoints + %s WHERE id=%s",(scores["murdered"],user["id"]))
                                cursor.execute("UPDATE christmasawake2026 SET pendingpoints = pendingpoints + %s WHERE role='traitor'",(scores["murder"],))
                                cursor.execute("UPDATE christmasawake2026 SET deadcount = 3,status='murdered' WHERE id=%s",(user["id"],))
                            else:
                                cursor.execute("UPDATE christmasawake2026 SET deadcount=1,status='wounded' WHERE id=%s",(user["id"],))
                        if user["banishcount"] >= thresholds["banishthreshold"] and banishedcount < maxbanishable:
                            cursor.execute("UPDATE christmasawake2026 SET pendingpoints = pendingpoints + %s WHERE id=%s",(scores["banished"],user["id"]))
                            cursor.execute("UPDATE christmasawake2026 SET deadcount = 3 WHERE id=%s",(user["id"],))
                            banishedcount = banishedcount + 1
                            if user["role"] == "traitor":
                                cursor.execute("UPDATE christmasawake2026 SET status = 'banishedtraitor' WHERE id=%s",(user["id"],))
                                cursor.execute("UPDATE christmasawake2026 SET recruitable = False WHERE id=%s",(user["id"],))
                            else:
                                cursor.execute("UPDATE christmasawake2026 SET status = 'banishedfaithful' WHERE id=%s",(user["id"],))
                        if user["recruitcount"] > 0 and user["recruitcount"] >= thresholds["recruitthreshold"]:
                            cursor.execute("UPDATE christmasawake2026 SET role='traitor' WHERE id=%s",(user["id"],))
                        cursor.execute("UPDATE christmasawake2026 SET murdercount=0,banishcount=0,recruitcount=0 WHERE id=%s",(user["id"],))
                    # Unused votes from the previous day (and anything held by the dead) do not carry over.
                    cursor.execute("UPDATE christmasawake2026 SET murdervotes = 0, banishvotes = 0")
                    cursor.execute("UPDATE christmasawake2026 SET murdervotes = 1 WHERE role = 'traitor' AND (deadcount=0 OR (deadcount=1 AND status='wounded')) AND EXISTS (SELECT 1 FROM christmasawake2026_admin WHERE active = 1 AND murdersallowed = True)")
                    cursor.execute("UPDATE christmasawake2026 SET banishvotes = 1 WHERE (deadcount=0 OR (deadcount=1 AND status='wounded')) AND EXISTS (SELECT 1 FROM christmasawake2026_admin WHERE active = 1 AND banishallowed = True)")
                    cursor.execute("UPDATE christmasawake2026 SET votedtobanish = nextvotedtobanish, nextvotedtobanish = ''")
                    cursor.execute("UPDATE christmasawake2026 SET score = score + pendingpoints")
                    cursor.execute("UPDATE christmasawake2026 SET pendingpoints = 0")
                    cursor.execute("SELECT gameactive FROM christmasawake2026_admin WHERE active = 1")
                    activegameactive = cursor.fetchone()
                    cursor.execute("SELECT gameactive FROM christmasawake2026_admin WHERE next = 1")
                    nextgameactive = cursor.fetchone()
                    if activegameactive and nextgameactive and activegameactive[0] == 1 and nextgameactive[0] == 0:
                        # The game is ending, award points to the traitors
                        cursor.execute("UPDATE christmasawake2026 SET score = score + 250 where role='traitor' and deadcount=0")
                    # Next many rows roll on the admin table
                    cursor.execute("UPDATE christmasawake2026_admin set active=NULL");
                    cursor.execute("UPDATE christmasawake2026_admin set active=1 WHERE next=1");
                    cursor.execute("SELECT id FROM christmasawake2026_admin WHERE next = 1 ORDER BY id ASC LIMIT 1 FOR UPDATE")
                    next_id = cursor.fetchone()
                    if next_id is None:
                        next_id = (0,)
                    cursor.execute("SELECT id FROM christmasawake2026_admin WHERE id > %s ORDER BY id ASC LIMIT 1 FOR UPDATE", (next_id[0],))
                    following_row = cursor.fetchone()
                    cursor.execute("UPDATE christmasawake2026_admin set next=NULL");
                    if following_row:
                        cursor.execute("UPDATE christmasawake2026_admin SET next = 1 WHERE id = %s", (following_row[0],))
                    else:
                        cursor.execute("INSERT INTO christmasawake2026_admin (next,gameactive) VALUES (1,%s)", (nextgameactive[0],))
                    conn.commit()
                    _last_rollover = time.monotonic()
                except Exception:
                    conn.rollback()
                    raise
                finally:
                    conn.close()
            case _:
                self.set_status(400)
                self.write("Action unknown")
                return
        self.write("{}")

class ScoringHandler(ScorerHandler):
    @tornado.web.authenticated
    def get(self):
        self.render("scoring.html")

class ManagePageHandler(AdminHandler):
    @tornado.web.authenticated
    def get(self):
        self.render("manage.html")

class DayAdminPageHandler(AdminHandler):
    @tornado.web.authenticated
    def get(self):
        self.render("dayadmin.html")

class DayAdminHandler(AdminHandler):
    @tornado.web.authenticated
    def get(self):
        user,password = load_mysql_creds()
        conn = mysql.connect(host="localhost", user=user, password=password, database="scouts")
        cursor = conn.cursor()
        cursor.execute("SELECT id,active,next,gameactive,rolesrevealed,murdersallowed,banishallowed,traitorsmessage,faithfulmessage FROM christmasawake2026_admin")
        res = cursor.fetchall()
        keys = ["id","active","next","gameactive","rolesrevealed","murdersallowed","banishallowed","traitorsmessage","faithfulmessage"]
        data = [dict(zip(keys, row)) for row in res]
        self.write(json.dumps(data))

    @tornado.web.authenticated
    def patch(self):
        fields = self.json_body()
        required = ("id","active","next","gameactive","rolesrevealed","murdersallowed","banishallowed","faithfulmessage","traitorsmessage")
        missing = [k for k in required if k not in fields]
        if missing:
            self.set_status(400)
            self.write("Missing fields: " + ", ".join(missing))
            return
        user,password = load_mysql_creds()
        conn = mysql.connect(host="localhost", user=user, password=password, database="scouts")
        cursor = conn.cursor()
        cursor.execute("UPDATE christmasawake2026_admin SET active=%s,next=%s,gameactive=%s,rolesrevealed=%s,murdersallowed=%s,banishallowed=%s,faithfulmessage=%s,traitorsmessage=%s WHERE id=%s",(fields["active"] if fields["active"] else None, fields["next"] if fields["next"] else None, fields["gameactive"], fields["rolesrevealed"], fields["murdersallowed"], fields["banishallowed"], fields["faithfulmessage"], fields["traitorsmessage"], fields["id"]))
        conn.commit()
        self.write("{}")

class UserPageHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        self.render("user.html")

class BanishPageHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        self.render("banish.html")

class BanishHandler(BaseHandler):
    @tornado.web.authenticated
    def patch(self,slug):
        name, uid = self.player_creds()
        user,password = load_mysql_creds()
        conn = mysql.connect(host="localhost", user=user, password=password, database="scouts")
        cursor = conn.cursor()
        try:
            target = find_vote_target(cursor, slug)
            if target is None:
                self.write({'status': "That player cannot be banished"})
                return
            if target[1] == name:
                self.write({'status': "You cannot vote to banish yourself"})
                return
            if not spend_vote(cursor, name, uid, "banishvotes"):
                self.write({'status': VOTES_USED_MESSAGE})
                return
            cursor.execute("UPDATE christmasawake2026 SET banishcount = banishcount + 1 WHERE id=%s",(target[0],))
            cursor.execute("UPDATE christmasawake2026 SET nextvotedtobanish=%s WHERE name=%s AND uid=%s",(target[1],name,uid))
            conn.commit()
            self.write({'status': "Vote received"})
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

class MurderPageHandler(TraitorHandler):
    @tornado.web.authenticated
    def get(self):
        self.render("murder.html")

class MurderHandler(TraitorHandler):
    @tornado.web.authenticated
    def patch(self,slug):
        name, uid = self.player_creds()
        user,password = load_mysql_creds()
        conn = mysql.connect(host="localhost", user=user, password=password, database="scouts")
        cursor = conn.cursor()
        try:
            # Same rule the Murder page uses to build its list: alive and not a traitor.
            target = find_vote_target(cursor, slug, "AND role != 'traitor'")
            if target is None:
                self.write({'status': "That player cannot be murdered"})
                return
            if not spend_vote(cursor, name, uid, "murdervotes"):
                self.write({'status': VOTES_USED_MESSAGE})
                return
            cursor.execute("UPDATE christmasawake2026 SET murdercount = murdercount + 1 WHERE id=%s",(target[0],))
            conn.commit()
            self.write({'status': "Vote received"})
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

class RecruitHandler(TraitorHandler):
    @tornado.web.authenticated
    def patch(self,slug):
        name, uid = self.player_creds()
        user,password = load_mysql_creds()
        conn = mysql.connect(host="localhost", user=user, password=password, database="scouts")
        cursor = conn.cursor()
        try:
            # Recruiting shares the traitors' single daily vote with murdering.
            target = find_vote_target(cursor, slug, "AND role != 'traitor' AND recruitable = 1")
            if target is None:
                self.write({'status': "That player cannot be recruited"})
                return
            if not spend_vote(cursor, name, uid, "murdervotes"):
                self.write({'status': VOTES_USED_MESSAGE})
                return
            cursor.execute("UPDATE christmasawake2026 SET recruitcount = recruitcount + 1 WHERE id=%s",(target[0],))
            conn.commit()
            self.write({'status': "Vote received"})
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

class RulesHandler(BaseHandler):
    def get(self):
        self.render("rules.html")

#class ThresholdHandler(BaseHandler):
#    def get(self):
#        data = get_count_thresholds()
#        self.write(json.dumps(data))
#
#class VotingTimeHandler(BaseHandler):
#    def is_voting_valid(self):
#        user,password = load_mysql_creds()
#        conn = mysql.connect(host="localhost", user=user, password=password, database="scouts")
#        cursor = conn.cursor()
#        cursor.execute("SELECT murdervotes,banishvotes FROM christmasawake2026 WHERE name=%s AND uid=%s",(self.get_signed_cookie("user").decode("utf-8"),self.get_signed_cookie("uuid").decode("utf-8")))
#        res = cursor.fetchall()
#        if len(res) == 0:
#            res = [(0, 0),]
#        now = datetime.datetime.now().minute
#        return now >= 55 and now < 60 and (res[0][0] > 0 or res[0][1] > 0)
#    
#    @tornado.web.authenticated
#    def get(self):
#        data = {"vote": self.is_voting_valid()}
#        self.write(json.dumps(data))
#    
#    @tornado.web.authenticated
#    def put(self):
#        user,password = load_mysql_creds()
#        conn = mysql.connect(host="localhost", user=user, password=password, database="scouts")
#        cursor = conn.cursor()
#        action = tornado.escape.json_decode(self.request.body)["action"]
#        targetname = tornado.escape.json_decode(self.request.body)["targetname"]
#        targetuuid = tornado.escape.json_decode(self.request.body)["targetuuid"]
#        match(action):
#            case "murder":
#                #Check I am allowed to murder
#                #Check target exists
#                #Add 1 to target murdercount
#                # Same for banish
#                cursor.execute("SELECT id,role,name,score,murdercount,recruitcount,banishcount FROM christmasawake2026")
#                res = cursor.fetchall()
#                keys = ["id","role","name","score","murdercount","recruitcount","banishcount"]
#                data = [dict(zip(keys, row)) for row in res]
#                thresholds = get_count_thresholds()
#                scores = get_scores()
#                for user in data:
#                    if user["murdercount"] >= thresholds["murderthreshold"]:
#                        cursor.execute("UPDATE christmasawake2026 SET pendingpoints = pendingpoints + %s WHERE id=%s",(scores["murder"],user["id"]))
#                        conn.commit()
#                    if user["banishcount"] >= thresholds["banishthreshold"]:
#                        cursor.execute("UPDATE christmasawake2026 SET pendingpoints = pendingpoints + %s WHERE id=%s",(scores["banish"],user["id"]))
#                        conn.commit()
#                    if user["recruitcount"] >= thresholds["recruitthreshold"]:
#                        cursor.execute("UPDATE christmasawake2026 SET role='traitor' WHERE id=%s",(user["id"],))
#                        conn.commit()
#                    cursor.execute("UPDATE christmasawake2026 SET murdercount=0,banishcount=0,recruitcount=0 WHERE id=%s",(user["id"],))
#                    conn.commit()
#                cursor.execute("UPDATE christmasawake2026 SET murdervotes = 1 WHERE role='traitor'")
#                conn.commit()
#                cursor.execute("UPDATE christmasawake2026 SET banishvotes = 1")
#                conn.commit()
#                self.write("{}")
#            case _:
#                self.set_status(400)
#                self.write("Action unknown")

class WhoAmIHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        user,password = load_mysql_creds()
        conn = mysql.connect(host="localhost", user=user, password=password, database="scouts")
        cursor = conn.cursor()
        cursor.execute("SELECT name,score,role,status,shieldcount FROM christmasawake2026 WHERE name=%s AND uid=%s",(self.get_signed_cookie("user").decode("utf-8"),self.get_signed_cookie("uuid").decode("utf-8")))
        res = cursor.fetchall()
        keys = ["name", "score", "role", "status", "shieldcount"]
        data = [dict(zip(keys, row)) for row in res]
        if self.roles_hidden:
            data[0]["role"] = "Hidden"
            data[0]["status"] = "Hidden"
        self.write(json.dumps(data))

class PerksPageHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        self.render("perks.html")

class PerksHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        user,password = load_mysql_creds()
        conn = mysql.connect(host="localhost", user=user, password=password, database="scouts")
        cursor = conn.cursor()
        cursor.execute("SELECT id,name,cost FROM christmasawake2026_perks ORDER BY cost ASC")
        res = cursor.fetchall()
        keys = ["id", "name", "cost"]
        data = [dict(zip(keys, row)) for row in res]
        self.write(json.dumps(data))

    @tornado.web.authenticated
    def patch(self):
        name, uid = self.player_creds()
        body = self.json_body()
        perkid = self.int_field(body, "perk")
        user,password = load_mysql_creds()
        conn = mysql.connect(host="localhost", user=user, password=password, database="scouts")
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT cost,name FROM christmasawake2026_perks WHERE id=%s",(perkid,))
            perk = cursor.fetchone()
            if perk is None:
                self.set_status(400)
                self.write("That perk does not exist")
                return
            list_price, perk_name = perk

            activity_id = None
            if perk_name == "Activity vote":
                # The player chooses how many points to put behind an activity.
                price = self.int_field(body, "cost")
                activity_id = self.int_field(body, "specialid")
                if price <= 0 or price > 10000:
                    self.set_status(400)
                    self.write("Choose a number of points between 1 and 10000")
                    return
                cursor.execute("SELECT activityid FROM christmasawake2026_activities WHERE activityid=%s AND slotid IS NULL",(activity_id,))
                if cursor.fetchone() is None:
                    self.set_status(400)
                    self.write("That activity cannot be voted for")
                    return
            else:
                # Fixed price: always charge the list price, never the client's number.
                price = list_price

            if price > 0:
                # Check the balance and take the points in one statement.
                cursor.execute("UPDATE christmasawake2026 SET pendingpoints = pendingpoints - %s WHERE name=%s AND uid=%s AND (score + LEAST(pendingpoints, 0)) >= %s",(price,name,uid,price))
                if cursor.rowcount != 1:
                    conn.rollback()
                    self.set_status(400)
                    self.write("You must be able to pay the right price")
                    return

            match(perk_name):
                case "Shield":
                    cursor.execute("UPDATE christmasawake2026 SET shieldcount = 2 WHERE name=%s and uid=%s", (name, uid))
                case "Activity vote":
                    cursor.execute("UPDATE christmasawake2026_activities SET vote = vote + %s WHERE activityid=%s", (price, activity_id))
                case _:
                    cursor.execute("UPDATE christmasawake2026 SET purchasedperks = JSON_ARRAY_APPEND(purchasedperks, '$', %s) WHERE name=%s AND uid=%s",(perk_name, name, uid))
            conn.commit()
            self.write("{}")
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

async def main():
    app = make_app()
    app.listen(8888, address="0.0.0.0", xheaders=True, max_body_size=20*1024*1024)
    await asyncio.Event().wait()

if __name__ == "__main__":
    asyncio.run(main())
