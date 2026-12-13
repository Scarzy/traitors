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
							if (score["shielded"] > 0) {
								var picture = document.createElement("picture")
								var source = document.createElement("source")
								source.srcset = "images/logo_shield_transparent.webp";
								source.type = "image/webp";
								var shield = document.createElement("img");
								shield.src = "images/logo_shield_transparent.png";
								shield.width = 40;
								picture.appendChild(source);
								picture.appendChild(shield);
								document.getElementById("firstplacename").appendChild(picture);
							}
							break;
						case 1:
							document.getElementById("secondplacename").textContent = score["name"]
							document.getElementById("secondplacescore").textContent = score["score"]
							document.getElementById("secondplacevotedfor").textContent = score["banished"]
							if (score["shielded"] > 0) {
								var picture = document.createElement("picture")
								var source = document.createElement("source")
								source.srcset = "images/logo_shield_transparent.webp";
								source.type = "image/webp";
								var shield = document.createElement("img");
								shield.src = "images/logo_shield_transparent.png";
								shield.width = 40;
								picture.appendChild(source);
								picture.appendChild(shield);
								document.getElementById("secondplacename").appendChild(picture);
							}
							break;
						case 2:
							document.getElementById("thirdplacename").textContent = score["name"]
							document.getElementById("thirdplacescore").textContent = score["score"]
							document.getElementById("thirdplacevotedfor").textContent = score["banished"]
							if (score["shielded"] > 0) {
								var picture = document.createElement("picture")
								var source = document.createElement("source")
								source.srcset = "images/logo_shield_transparent.webp";
								source.type = "image/webp";
								var shield = document.createElement("img");
								shield.src = "images/logo_shield_transparent.png";
								shield.width = 40;
								picture.appendChild(source);
								picture.appendChild(shield);
								document.getElementById("thirdplacename").appendChild(picture);
							}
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

							var picture = document.createElement("picture")
							var source = document.createElement("source")
							var shield = document.createElement("img");
							if (score["shielded"] > 0) {
								source.srcset = "images/logo_shield_transparent.webp";
								source.type = "image/webp";
								picture.appendChild(source);
								picture.appendChild(shield);
								shield.src = "images/logo_shield_transparent.png";
							}
							shield.width = 40;
							row.insertCell(-1).replaceChildren(picture);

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

