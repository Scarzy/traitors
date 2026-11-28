#!/usr/bin/env python3

import os
import uuid
import math
import json
import yaml
import random
import asyncio
import tornado
import datetime
import mysql.connector as mysql

def load_cookie_creds():
    with open("creds.yaml") as stream:
        try:
            data = yaml.safe_load(stream)
            cookie = data["cookiesecret"]
        except:
            print("Whoops...")
    return cookie

def load_mysql_creds():
    with open("creds.yaml") as stream:
        try:
            data = yaml.safe_load(stream)
            user = data["user"]
            password = data["password"]
        except:
            print("Whoops...")
    return user,password

def make_app():
    cookiesecret = load_cookie_creds()
    settings = {
            "login_url": "/",
            "cookie_secret": cookiesecret,
            "template_path": os.path.join(os.path.dirname(__file__),"templates"),
            }
    return tornado.web.Application([
        (r"/(favicon\.ico)",tornado.web.StaticFileHandler,{"path": os.path.join(os.path.dirname(__file__),"static","images"), "default_filename": "favicon.ico"}),
        (r"/", ScoreboardHandler),
        (r"/login", LoginHandler),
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
        (r"/user", UserPageHandler),
        (r"/users", UsersHandler),
        (r"/traitors", TraitorsListHandler),
        (r"/peoples", PeopleListHandler),
        (r"/whoami", WhoAmIHandler),
        (r"/users/([0-9]+)", UsersHandler),
        (r"/action/([0-9]+)", ActionHandler),
        (r"/majoraction", MajorActionHandler),
        (r"/thresholds", ThresholdHandler),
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
        (r'/(.*\..*)', tornado.web.StaticFileHandler, {'path': "static"}),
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
    
    murderthreshold = math.ceil(2/3 * traitorentries)
    recruitthreshold = math.ceil(2/3 * traitorentries)
    banishthreshold = math.ceil(1/3 * totalentries)

    return {"murderthreshold": murderthreshold, "recruitthreshold": recruitthreshold, "banishthreshold": banishthreshold}

def get_scores():
    return {"murder": -100,
            "banish": -100,
            }

class PageHandler(tornado.web.RequestHandler):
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
    def is_logged_in(self):
        return self.get_signed_cookie("uuid") and self.get_signed_cookie("user")

    def get_template_namespace(self):
        namespace = super().get_template_namespace()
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
    def get(self, creds=None):
        self.render("login.html")
    
    def post(self):
        uuid_str = str(uuid.uuid4())
        role = random.choices(["faithful","traitor"], weights=[86,14])[0] 
        if self.get_argument("not-traitor", default=None) == "not-traitor":
            role = "faithful"
        user,password = load_mysql_creds()
        conn = mysql.connect(host="localhost", user=user, password=password, database="scouts")
        cursor = conn.cursor()
        cursor.execute("INSERT INTO christmasawake2026 (name,uid,role) VALUES (%s,%s,%s) ON DUPLICATE KEY UPDATE name = VALUES(name)",(self.get_argument("name"),uuid_str, role))
        conn.commit()
        self.set_signed_cookie("user",self.get_argument("name"))
        self.set_signed_cookie("uuid",uuid_str)
        self.redirect("/user")

class ScorerHandler(BaseHandler):
    def get_current_user(self):
        if not self.is_logged_in:
            return False
        return self.is_scorer

class ScoresHandler(ScorerHandler):
    def get(self):
        user,password = load_mysql_creds()
        conn = mysql.connect(host="localhost", user=user, password=password, database="scouts")
        cursor = conn.cursor()
        cursor.execute("SELECT id,name,score,votedtobanish,shieldcount FROM christmasawake2026 ORDER BY score DESC")
        res = cursor.fetchall()
        keys = ["id", "name", "score", "banished", "shielded"]
        data = [dict(zip(keys, row)) for row in res]
        self.write(json.dumps(data))

    @tornado.web.authenticated
    def patch(self, slug):
        score = int(tornado.escape.json_decode(self.request.body)["score"])
        user,password = load_mysql_creds()
        conn = mysql.connect(host="localhost", user=user, password=password, database="scouts")
        cursor = conn.cursor()
        cursor.execute("UPDATE christmasawake2026 SET pendingpoints = pendingpoints + %s WHERE id=%s",(score,slug))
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
            res.append(slot + (activities_res[slot[3]],))
        keys = ["id", "start", "end", "activityid", "activityname"]
        data = [dict(zip(keys, row)) for row in res]
        self.write(json.dumps(data, default=str))

class ActivitiesHandler(BaseHandler):
    def get(self):
        user,password = load_mysql_creds()
        conn = mysql.connect(host="localhost", user=user, password=password, database="scouts")
        cursor = conn.cursor()
        cursor.execute("SELECT id,start,end,activityid FROM christmasawake2026_schedule ORDER BY start ASC")
        schedule_res = cursor.fetchall()
        cursor.execute("SELECT activityid,name FROM christmasawake2026_activities")
        activities_res = dict(cursor.fetchall())
        for slot in schedule_res:
            slot.append(activities_res[slot[3]])
        keys = ["id", "start", "end", "activityid", "activityname"]
        data = [dict(zip(keys, row)) for row in res]
        self.write(json.dumps(data))

class UsersHandler(AdminHandler):
    @tornado.web.authenticated
    def get(self):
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
        user,password = load_mysql_creds()
        conn = mysql.connect(host="localhost", user=user, password=password, database="scouts")
        cursor = conn.cursor()
        cursor.execute("UPDATE christmasawake2026 SET role=%s WHERE id=%s",(role,slug))
        conn.commit()
        self.write("{}")

class UserPerksHandler(ScorerHandler):
    @tornado.web.authenticated
    def get(self):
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

class TraitorsListHandler(TraitorHandler):
    @tornado.web.authenticated
    def get(self):
        user,password = load_mysql_creds()
        conn = mysql.connect(host="localhost", user=user, password=password, database="scouts")
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM christmasawake2026 WHERE role='traitor'")
        res = cursor.fetchall()
        random.shuffle(res)
        ret = ""
        for traitor in res:
            ret = ret + traitor[0] + "<br>"
        self.write({'resp': ret})

class PeopleListHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        user,password = load_mysql_creds()
        conn = mysql.connect(host="localhost", user=user, password=password, database="scouts")
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM christmasawake2026")
        res = random.sample(cursor.fetchall(), k=random.randrange(1,10))
        random.shuffle(res)
        ret = ""
        for person in res:
            ret = ret + person[0] + "<br>"
        self.write({'resp': ret})

class ActionHandler(BaseHandler):
    @tornado.web.authenticated
    def patch(self, slug):
        action = tornado.escape.json_decode(self.request.body)["action"]
        column = "count"
        match(action):
            case "murder":
                column = action + column
                pass
            case "recruit":
                column = action + column
                pass
            case "banish":
                column = action + column
                pass
            case "score":
                score = int(tornado.escape.json_decode(self.request.body)["score"])
                user,password = load_mysql_creds()
                conn = mysql.connect(host="localhost", user=user, password=password, database="scouts")
                cursor = conn.cursor()
                cursor.execute("UPDATE christmasawake2026 SET pendingpoints = pendingpoints + %s WHERE id=%s",(score,slug))
                conn.commit()
                self.write("{}")
                return
            case _:
                self.set_status(400)
                self.write("Action unknown {}".format(action))
                return
        user,password = load_mysql_creds()
        conn = mysql.connect(host="localhost", user=user, password=password, database="scouts")
        cursor = conn.cursor()
        cursor.execute("UPDATE christmasawake2026 SET %s = %s + 1 WHERE id=%s",(column,column,slug))
        conn.commit()
        self.write("{}")

class MajorActionHandler(AdminHandler):
    @tornado.web.authenticated
    def put(self):
        action = tornado.escape.json_decode(self.request.body)["action"]
        match(action):
            case "dayturnover":
                user,password = load_mysql_creds()
                conn = mysql.connect(host="localhost", user=user, password=password, database="scouts")
                cursor = conn.cursor()
                cursor.execute("SELECT id,role,name,score,murdercount,recruitcount,banishcount,shieldcount FROM christmasawake2026")
                res = cursor.fetchall()
                keys = ["id","role","name","score","murdercount","recruitcount","banishcount", "shieldcount"]
                data = [dict(zip(keys, row)) for row in res]
                thresholds = get_count_thresholds()
                scores = get_scores()
                cursor.execute("UPDATE christmasawake2026 SET deadcount = deadcount - 1")
                conn.commit()
                cursor.execute("UPDATE christmasawake2026 SET deadcount = 0 WHERE deadcount<0")
                conn.commit()
                cursor.execute("UPDATE christmasawake2026 SET shieldcount = shieldcount - 1")
                conn.commit()
                cursor.execute("UPDATE christmasawake2026 SET shieldcount = 0 WHERE shieldcount<0")
                conn.commit()
                for user in data:
                    if user["murdercount"] >= thresholds["murderthreshold"] and user["shieldcount"] <= 0:
                        cursor.execute("UPDATE christmasawake2026 SET pendingpoints = pendingpoints + %s WHERE id=%s",(scores["murder"],user["id"]))
                        conn.commit()
                        cursor.execute("UPDATE christmasawake2026 SET deadcount = 3 WHERE id=%s",(user["id"],))
                        conn.commit()
                    if user["banishcount"] >= thresholds["banishthreshold"]:
                        cursor.execute("UPDATE christmasawake2026 SET pendingpoints = pendingpoints + %s WHERE id=%s",(scores["banish"],user["id"]))
                        conn.commit()
                        cursor.execute("UPDATE christmasawake2026 SET deadcount = 3 WHERE id=%s",(user["id"],))
                        conn.commit()
                        cursor.execute("UPDATE christmasawake2026 SET recruitable = False WHERE id=%s",(user["id"],))
                        conn.commit()
                    if user["recruitcount"] >= thresholds["recruitthreshold"]:
                        cursor.execute("UPDATE christmasawake2026 SET role='traitor' WHERE id=%s",(user["id"],))
                        conn.commit()
                    cursor.execute("UPDATE christmasawake2026 SET murdercount=0,banishcount=0,recruitcount=0 WHERE id=%s",(user["id"],))
                    conn.commit()
                cursor.execute("UPDATE christmasawake2026 SET murdervotes = 1 WHERE role='traitor'")
                conn.commit()
                cursor.execute("UPDATE christmasawake2026 SET banishvotes = 1")
                conn.commit()
                cursor.execute("UPDATE christmasawake2026 SET votedtobanish = nextvotedtobanish, nextvotedtobanish = ''")
                conn.commit()
                cursor.execute("UPDATE christmasawake2026 SET score = score + pendingpoints")
                conn.commit()
                self.write("{}")
            case _:
                self.set_status(400)
                self.write("Action unknown")

class ScoringHandler(ScorerHandler):
    @tornado.web.authenticated
    def get(self):
        self.render("scoring.html")

class ManagePageHandler(AdminHandler):
    @tornado.web.authenticated
    def get(self):
        self.render("manage.html")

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
        user,password = load_mysql_creds()
        conn = mysql.connect(host="localhost", user=user, password=password, database="scouts")
        cursor = conn.cursor()
        cursor.execute("SELECT banishvotes FROM christmasawake2026 WHERE name=%s AND uid=%s",(self.get_signed_cookie("user").decode("utf-8"),self.get_signed_cookie("uuid").decode("utf-8")))
        res = cursor.fetchall()
        if len(res) == 0:
            res = [(0,),]
        if res[0][0] > 0:
            cursor.execute("UPDATE christmasawake2026 SET banishcount = banishcount + 1 WHERE id=%s",(slug,))
            conn.commit()
            cursor.execute("SELECT name FROM christmasawake2026 WHERE id=%s",(slug,))
            res = cursor.fetchall()
            if len(res) == 0:
                res = [("",),]
            name = res[0][0]
            cursor.execute("UPDATE christmasawake2026 SET nextvotedtobanish=%s WHERE name=%s AND uid=%s",(name,self.get_signed_cookie("user").decode("utf-8"),self.get_signed_cookie("uuid").decode("utf-8")))
            conn.commit()
            cursor.execute("UPDATE christmasawake2026 SET banishvotes = banishvotes - 1 WHERE name=%s AND uid=%s",(self.get_signed_cookie("user").decode("utf-8"),self.get_signed_cookie("uuid").decode("utf-8")))
            conn.commit()
        self.write("{}")

class MurderPageHandler(TraitorHandler):
    @tornado.web.authenticated
    def get(self):
        self.render("murder.html")

class MurderHandler(TraitorHandler):
    @tornado.web.authenticated
    def patch(self,slug):
        user,password = load_mysql_creds()
        conn = mysql.connect(host="localhost", user=user, password=password, database="scouts")
        cursor = conn.cursor()
        cursor.execute("SELECT murdervotes FROM christmasawake2026 WHERE name=%s AND uid=%s",(self.get_signed_cookie("user").decode("utf-8"),self.get_signed_cookie("uuid").decode("utf-8")))
        res = cursor.fetchall()
        if len(res) == 0:
            res = [(0,),]
        if res[0][0] > 0:
            cursor.execute("UPDATE christmasawake2026 SET murdercount = murdercount + 1 WHERE id=%s",(slug,))
            conn.commit()
            cursor.execute("UPDATE christmasawake2026 SET murdervotes = murdervotes - 1 WHERE name=%s AND uid=%s",(self.get_signed_cookie("user").decode("utf-8"),self.get_signed_cookie("uuid").decode("utf-8")))
            conn.commit()
        self.write("{}")

class RecruitHandler(TraitorHandler):
    @tornado.web.authenticated
    def patch(self,slug):
        user,password = load_mysql_creds()
        conn = mysql.connect(host="localhost", user=user, password=password, database="scouts")
        cursor = conn.cursor()
        cursor.execute("SELECT murdervotes FROM christmasawake2026 WHERE name=%s AND uid=%s",(self.get_signed_cookie("user").decode("utf-8"),self.get_signed_cookie("uuid").decode("utf-8")))
        res = cursor.fetchall()
        if len(res) == 0:
            res = [(0,),]
        if res[0][0] > 0:
            cursor.execute("UPDATE christmasawake2026 SET recruitcount = recruitcount + 1 WHERE id=%s",(slug,))
            conn.commit()
            cursor.execute("UPDATE christmasawake2026 SET murdervotes = murdervotes - 1 WHERE name=%s AND uid=%s",(self.get_signed_cookie("user").decode("utf-8"),self.get_signed_cookie("uuid").decode("utf-8")))
            conn.commit()
        self.write("{}")

class RulesHandler(BaseHandler):
    def get(self):
        self.render("rules.html")

class ThresholdHandler(BaseHandler):
    def get(self):
        data = get_count_thresholds()
        self.write(json.dumps(data))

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
        cursor.execute("SELECT name,score,role,shieldcount FROM christmasawake2026 WHERE name=%s AND uid=%s",(self.get_signed_cookie("user").decode("utf-8"),self.get_signed_cookie("uuid").decode("utf-8")))
        res = cursor.fetchall()
        keys = ["name", "score", "role", "shieldcount"]
        data = [dict(zip(keys, row)) for row in res]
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
        user_cookie = self.get_signed_cookie("user")
        uuid_cookie = self.get_signed_cookie("uuid")
        if not user_cookie or not uuid_cookie:
            return False
        perkid = int(tornado.escape.json_decode(self.request.body)["perk"])
        cost = int(tornado.escape.json_decode(self.request.body)["cost"])
        user,password = load_mysql_creds()
        conn = mysql.connect(host="localhost", user=user, password=password, database="scouts")
        cursor = conn.cursor()
        cursor.execute("SELECT cost,name FROM christmasawake2026_perks WHERE id=%s",(perkid,))
        perks_res = cursor.fetchall()
        if len(perks_res) == 0:
            perks_res = [(0,""),]
        cursor.execute("SELECT score,pendingpoints FROM christmasawake2026 WHERE name=%s AND uid=%s",(user_cookie.decode("utf-8"), uuid_cookie.decode("utf-8")))
        user_res = cursor.fetchall()
        if len(user_res) == 0:
            user_res = [(0,0),]
        user_points = user_res[0][0]
        if user_res[0][1] < 0:
            user_points = user_points + user_res[0][1]
        if cost < perks_res[0][0] or cost < 0 or cost > user_points:
            # Do not award
            self.set_status(400)
            self.write("You must be able to pay the right price")
            return
        else:
            cursor.execute("UPDATE christmasawake2026 SET pendingpoints = pendingpoints - %s WHERE name=%s AND uid=%s",(cost, user_cookie.decode("utf-8"), uuid_cookie.decode("utf-8")))
            conn.commit()
            if perk == "Shield":
                cursor.execute("UPDATE christmasawake2026 SET shieldcount = 3 WHERE id=%s", (slug,))
                conn.commit()
            cursor.execute("UPDATE christmasawake2026 SET purchasedperks = JSON_ARRAY_APPEND(purchasedperks, '$', %s) WHERE name=%s AND uid=%s",(perks_res[0][1], user_cookie.decode("utf-8"), uuid_cookie.decode("utf-8")))
            conn.commit()
            self.write("{}")

async def main():
    app = make_app()
    app.listen(8888, address="127.0.0.1", xheaders=True, max_body_size=20*1024*1024)
    await asyncio.Event().wait()

if __name__ == "__main__":
    asyncio.run(main())
