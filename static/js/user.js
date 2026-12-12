var get_whoami = function() {
	fetch("/whoami")
	.then(res => res.json())
	.then(out => {
			document.getElementById("users_name").innerHTML = out[0]["name"]
			document.getElementById("users_score").innerHTML = out[0]["score"]
			document.getElementById("role_hidden").innerHTML = out[0]["role"]
		}
	)
	.catch(err => console.log(err))
}

var start_timers = function() {
	setInterval(get_whoami, 60000);
	setInterval(get_message, 60000);
}

var get_message = function() {
	fetch("/messageoftheday")
	.then(res => res.json())
	.then(out => {
			document.getElementById("peoplelist").innerHTML = out["resp"]
		}
	)
	.catch(err => console.log(err))
}

