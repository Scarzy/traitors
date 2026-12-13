var get_schedule = function() {
	fetch("/timeline")
	.then(res => res.json())
	.then(out => {
			const tbody = document.getElementById("scheduletable");
			const fragment = document.createDocumentFragment();
			out.forEach(
				function(item, i) {
					var row = document.createElement("tr");
					row.classList.add("traitors-font");

					var start = document.createElement("h4");
					start.classList.add("traitors-font");
					start.textContent = item["start"]
					row.insertCell(0).replaceChildren(start);

					var end = document.createElement("h4");
					end.classList.add("traitors-font");
					end.textContent = item["end"]
					row.insertCell(1).replaceChildren(end)

					var name = document.createElement("h4");
					name.classList.add("traitors-font");
					name.textContent = item["activityname"];
					row.insertCell(2).replaceChildren(name);

					fragment.appendChild(row);
				}
			)
			tbody.replaceChildren(fragment);
		}
	)
	.catch(err => console.log(err))
}

var start_timers = function() {
	setInterval(get_schedule, 60000);
}

