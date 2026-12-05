var get_banishable = function() {
	fetch("/banishable")
	.then(res => res.json())
	.then(out => {
			const banishselect = document.getElementById("banish-select");
			out.forEach(
				function(score, i) {
					var option = document.createElement("OPTION");
					option.text = score["name"];
					option.value = score["id"];
					banishselect.add(option);
				}
			)
			const banishbutton = document.getElementById("banish-button");
			banishbutton.addEventListener("click", () => banish_action());
		}
	)
	.catch(err => console.log(err))
}

const banish_action = function () {
	fetch(`/banish/`.concat(document.getElementById("banish-select").value), {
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
		console.log(`Banished `, document.getElementById("banish-select").options[document.getElementById("banish-select").selectedIndex].text)
		alert(data["status"])
	})
	.catch(err => console.error("Failed to update role:", err));
};

