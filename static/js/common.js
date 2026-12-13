var update_logo = function() {
	fetch("/whoami")
	.then(res => res.json())
	.then(out => {
			if (out[0]["status"] == "banishedtraitor") {
				document.getElementById("logoimage").src = "images/logo_banished.png"
				document.getElementById("logopicture").srcset = "images/logo_banished.webp"
			} else if (out[0]["status"] == "banishedfaithful") {
				document.getElementById("logoimage").src = "images/logo_banished.png"
				document.getElementById("logopicture").srcset = "images/logo_banished.webp"
			} else if (out[0]["shieldcount"] > 0) {
				document.getElementById("logoimage").src = "images/logo_shield_transparent.png"
				document.getElementById("logopicture").srcset = "images/logo_shield_transparent.webp"
			}
		}
	)
	.catch(err => console.log(err))
}
