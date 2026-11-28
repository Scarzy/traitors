var get_whoami = function() {
	fetch("/whoami")
	.then(res => res.json())
	.then(out => {
			document.getElementById("users_name").innerHTML = out[0]["name"]
			document.getElementById("users_score").innerHTML = out[0]["score"]
			if (out[0]["shieldcount"] > 0) {
				document.getElementById("logoimage").src = "images/logo_shield_transparent.png"
			}
		}
	)
	.catch(err => console.log(err))
}

var start_timers = function() {
	setInterval(get_whoami, 60000);
}

var get_traitors = function() {
	fetch("/traitors")
	.then(res => res.json())
	.then(out => {
			document.getElementById("peoplelist").innerHTML = out["resp"]
		}
	)
	.catch(err => console.log(err))
}

var get_people = function() {
	fetch("/peoples")
	.then(res => res.json())
	.then(out => {
			document.getElementById("peoplelist").innerHTML = out["resp"]
		}
	)
	.catch(err => console.log(err))
}

