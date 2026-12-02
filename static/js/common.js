var update_logo = function() {
	fetch("/whoami")
	.then(res => res.json())
	.then(out => {
			if (out[0]["status"] == "banishedtraitor") {
				document.getElementById("logoimage").src = "images/logo_banished.png"
			} else if (out[0]["status"] == "banishedfaithful") {
				document.getElementById("logoimage").src = "images/logo_banished.png"
			} else if (out[0]["shieldcount"] > 0) {
				document.getElementById("logoimage").src = "images/logo_shield_transparent.png"
			}
		}
	)
	.catch(err => console.log(err))
}
