var get_whoami = function() {
	fetch("/whoami")
	.then(res => res.json())
	.then(out => {
			document.getElementById("users_name").textContent = out[0]["name"]
			document.getElementById("users_score").textContent = out[0]["score"]
			document.getElementById("role_hidden").textContent = out[0]["role"]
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
			const nodes = [];
			const addLine = function(text) {
				nodes.push(document.createTextNode(text), document.createElement("br"));
			};
			if (out["message"]) addLine(out["message"]);
			if (out["heading"]) addLine(out["heading"]);
			(out["names"] || []).forEach(addLine);
			document.getElementById("peoplelist").replaceChildren(...nodes);
		}
	)
	.catch(err => console.log(err))
}

