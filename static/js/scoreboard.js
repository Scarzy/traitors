var get_scores = function() {
	fetch("/scores")
	.then(res => res.json())
	.then(out => {
			const tbody = document.getElementById("fullscorestable");
			const fragment = document.createDocumentFragment();
			out.forEach(
				function(score, i) {
					switch (i) {
						case 0:
							document.getElementById("firstplacename").textContent = score["name"]
							document.getElementById("firstplacescore").textContent = score["score"]
							document.getElementById("firstplacevotedfor").textContent = score["banished"]
							var shield = document.createElement("img");
							if (score["shielded"] > 0) {
								shield.src = "images/logo_shield_transparent.png";
							}
							shield.width = 40;
							document.getElementById("firstplacename").appendChild(shield);
							break;
						case 1:
							document.getElementById("secondplacename").textContent = score["name"]
							document.getElementById("secondplacescore").textContent = score["score"]
							document.getElementById("secondplacevotedfor").textContent = score["banished"]
							var shield = document.createElement("img");
							if (score["shielded"] > 0) {
								shield.src = "images/logo_shield_transparent.png";
							}
							shield.width = 40;
							document.getElementById("secondplacename").appendChild(shield);
							break;
						case 2:
							document.getElementById("thirdplacename").textContent = score["name"]
							document.getElementById("thirdplacescore").textContent = score["score"]
							document.getElementById("thirdplacevotedfor").textContent = score["banished"]
							var shield = document.createElement("img");
							if (score["shielded"] > 0) {
								shield.src = "images/logo_shield_transparent.png";
							}
							shield.width = 40;
							document.getElementById("thirdplacename").appendChild(shield);
							break;
						default:
							var row = document.createElement("tr");
							row.classList.add("traitors-font");
							var position = document.createElement("h4");
							position.classList.add("traitors-font");
							position.textContent = i + 1 // Position, not index
							row.insertCell(-1).replaceChildren(position);

							var name = document.createElement("h4");
							name.classList.add("traitors-font");
							name.textContent = score["name"]
							row.insertCell(-1).replaceChildren(name)

							var userstatus = document.createElement("img");
							switch(score["status"]) {
								case "murdered":
									userstatus.src = "images/banner_murdered.png";
									break;
								case "wounded":
									userstatus.src = "images/banner_wounded.png";
									break;
								case "banishedtraitor":
									userstatus.src = "images/banner_banished_traitor.png";
									break;
								case "banishedfaithful":
									userstatus.src = "images/banner_banished_faithful.png";
									break;
							}
							userstatus.height = 40;
							row.insertCell(-1).replaceChildren(userstatus)

							var points = document.createElement("h4");
							points.classList.add("traitors-font");
							points.textContent = score["score"];
							row.insertCell(-1).replaceChildren(points);

							var blackboard = document.createElement("div");
							blackboard.classList.add("blackboard");
							var heading = document.createElement("h4");
							heading.classList.add("font-chalk");
							heading.textContent = score["banished"] + " ";
							blackboard.replaceChildren(heading);
							row.insertCell(-1).replaceChildren(blackboard);

							var shield = document.createElement("img");
							if (score["shielded"] > 0) {
								shield.src = "images/logo_shield_transparent.png";
							}
							shield.width = 40;
							row.insertCell(-1).replaceChildren(shield);

							fragment.appendChild(row);
							break;
					}
				}
			)
			tbody.replaceChildren(fragment);
		}
	)
	.catch(err => console.log(err))
}

var start_timers = function() {
	setInterval(get_scores, 10000);
}

