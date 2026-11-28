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
							document.getElementById("firstplacevotedfor").innerHTML = score["banished"]
							break;
						case 1:
							document.getElementById("secondplacename").textContent = score["name"]
							document.getElementById("secondplacescore").textContent = score["score"]
							document.getElementById("secondplacevotedfor").innerHTML = score["banished"]
							break;
						case 2:
							document.getElementById("thirdplacename").textContent = score["name"]
							document.getElementById("thirdplacescore").textContent = score["score"]
							document.getElementById("thirdplacevotedfor").innerHTML = score["banished"]
							break;
						default:
							var row = document.createElement("tr");
							row.classList.add("traitors-font");
							var position = document.createElement("h4");
							position.classList.add("traitors-font");
							position.innerHTML = i + 1 // Position, not index
							row.insertCell(0).replaceChildren(position);

							var name = document.createElement("h4");
							name.classList.add("traitors-font");
							name.innerHTML = score["name"]
							row.insertCell(1).replaceChildren(name)

							var points = document.createElement("h4");
							points.classList.add("traitors-font");
							points.innerHTML = score["score"];
							row.insertCell(2).replaceChildren(points);

							var blackboard = document.createElement("div");
							blackboard.classList.add("blackboard");
							var heading = document.createElement("h4");
							heading.classList.add("font-chalk");
							heading.innerHTML = score["banished"];
							blackboard.replaceChildren(heading);
							row.insertCell(3).replaceChildren(blackboard);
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
	setInterval(get_scores, 1000);
	setInterval(get_thresholds, 1000);
	setInterval(get_voting_valid, 1000);
}

var get_thresholds = function() {
	fetch("/thresholds")
	.then(res => res.json())
	.then(out => {
			document.getElementById("murderthreshold").textContent = out["murderthreshold"]
			document.getElementById("recruitthreshold").textContent = out["recruitthreshold"]
			document.getElementById("banishthreshold").textContent = out["banishthreshold"]
		}
	)
	.catch(err => console.log(err))
}

var get_voting_valid = function() {
	fetch("/votingtime")
	.then(res => res.json())
	.then(out => {
			//document.getElementById("murderthreshold").textContent = out["murderthreshold"]
			//document.getElementById("recruitthreshold").textContent = out["recruitthreshold"]
			//document.getElementById("banishthreshold").textContent = out["banishthreshold"]
		}
	)
	.catch(err => console.log(err))
}
