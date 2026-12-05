var get_murderable = function() {
	fetch("/murderable")
	.then(res => res.json())
	.then(out => {
			const murderselect = document.getElementById("murder-select");
			out.forEach(
				function(score, i) {
					var option = document.createElement("OPTION");
					option.text = score["name"];
					option.value = score["id"];
					murderselect.add(option);
				}
			)
			const murderbutton = document.getElementById("murder-button");
			murderbutton.addEventListener("click", () => murder_action());
			const recruitbutton = document.getElementById("recruit-button");
			recruitbutton.addEventListener("click", () => recruit_action());
		}
	)
	.catch(err => console.log(err))
}

const murder_action = function () {
	fetch(`/murder/`.concat(document.getElementById("murder-select").value), {
		method: "PATCH",
		headers: {
			"Content-Type": "application/json"
		},
		body: JSON.stringify({})
	})
	.then(res => {
		if (!res.ok) throw new Error(`Server error: ${res.status}`);
		return res.json();
	})
	.then(data => {
		console.log(`Banished `, document.getElementById("murder-select").options[document.getElementById("murder-select").selectedIndex].text)
		alert(data["status"])
	})
	.catch(err => console.error("Failed to update role:", err));
};

const recruit_action = function () {
	fetch(`/recruit/`.concat(document.getElementById("murder-select").value), {
		method: "PATCH",
		headers: {
			"Content-Type": "application/json"
		},
		body: JSON.stringify({})
	})
	.then(res => {
		if (!res.ok) throw new Error(`Server error: ${res.status}`);
		return res.json();
	})
	.then(data => {
		console.log(`Banished `, document.getElementById("murder-select").options[document.getElementById("murder-select").selectedIndex].text)
		alert(data["status"])
	})
	.catch(err => console.error("Failed to update role:", err));
};

