const update_day = function (day, index) {
	const dayId = `${index}`;
	fetch(`/days`, {
		method: "PATCH",
		headers: {
			"Content-Type": "application/json"
		},
		body: JSON.stringify({ id: `${day.id}`,
				       active: document.getElementById(`activefield${index}`).checked,
				       next: document.getElementById(`nextfield${index}`).checked,
				       gameactive: document.getElementById(`gameactivefield${index}`).checked,
				       rolesrevealed: document.getElementById(`rolesrevealedfield${index}`).checked,
				       murdersallowed: document.getElementById(`murdersfield${index}`).checked,
				       banishallowed: document.getElementById(`banishfield${index}`).checked,
				       faithfulmessage: document.getElementById(`faithfulfield${index}`).value,
				       traitorsmessage: document.getElementById(`traitorsfield${index}`).value,
	})
	})
	.then(res => {
		if (!res.ok) {
			throw new Error(`Server error: ${res.status}`);
		} else {
			document.getElementById(scoreId).value = 0;
		}
		return res.json();
	})
	.then(data => {
		console.log(`Updated day with id ${day.id}`, data);
		alert(`Updated day with id ${day.id}`);
	})
	.catch(err => { console.error("Failed to update day:", err); alert("Failed to update day"); });
};

const perform_major_action = function (action) {
	if (!confirm("Roll the day? This applies murders, banishments, scores and votes for everyone, and cannot be undone.")) {
		return;
	}
	fetch(`/majoraction`, {
		method: "PUT",
		headers: {
			"Content-Type": "application/json"
		},
		body: JSON.stringify({ action: action })
	})
	.then(res => res.text().then(text => ({ ok: res.ok, text: text })))
	.then(result => {
		if (!result.ok) {
			alert(result.text && !result.text.startsWith("<") ? result.text : "The day could not be rolled. Nothing was changed.");
			return;
		}
		console.log(`Performed action ${action}`);
		alert(`Performed action ${action}`);
		get_days();
	})
	.catch(err => { console.error("Failed to perform action:", err); alert("The day could not be rolled."); });
};

const add_major_action_listeners = function () {
	document.getElementById("dayturnover").addEventListener("click", () => perform_major_action("dayturnover"));
};

const get_days = function () {
	fetch("/days")
		.then(res => res.json())
		.then(out => {
				const tbody = document.getElementById("daystable");
				const fragment = document.createDocumentFragment();
				out.forEach(
					function (day, i) {
						var idsuffix = day[id]
						var row = document.createElement("tr");
						row.classList.add("traitors-font");
						
						var id = document.createElement("h5");
						id.classList.add("traitors-font");
						id.id = `idfield${i}`
						id.textContent = day["id"]
						row.insertCell(-1).replaceChildren(id)

						var active = document.createElement("input");
						active.classList.add("form-check-input");
						active.id = `activefield${i}`
						active.type = "checkbox"
						active.disabled = true
						if (day["active"] == 1) {
							active.checked = true;
						}
						row.insertCell(-1).replaceChildren(active)

						var next = document.createElement("input");
						next.classList.add("form-check-input");
						next.id = `nextfield${i}`
						next.type = "checkbox"
						next.disabled = true
						if (day["next"] == 1) {
							next.checked = true;
						}
						row.insertCell(-1).replaceChildren(next)

						var gameactive = document.createElement("input");
						gameactive.classList.add("form-check-input");
						gameactive.id = `gameactivefield${i}`
						gameactive.type = "checkbox"
						if (day["gameactive"] == 1) {
							gameactive.checked = true;
						}
						row.insertCell(-1).replaceChildren(gameactive)

						var rolesrevealed = document.createElement("input");
						rolesrevealed.classList.add("form-check-input");
						rolesrevealed.id = `rolesrevealedfield${i}`
						rolesrevealed.type = "checkbox"
						if (day["rolesrevealed"] == 1) {
							rolesrevealed.checked = true;
						}
						row.insertCell(-1).replaceChildren(rolesrevealed)

						var murdersallowed = document.createElement("input");
						murdersallowed.classList.add("form-check-input");
						murdersallowed.id = `murdersfield${i}`
						murdersallowed.type = "checkbox"
						if (day["murdersallowed"] == 1) {
							murdersallowed.checked = true;
						}
						row.insertCell(-1).replaceChildren(murdersallowed)

						var banishallowed = document.createElement("input");
						banishallowed.classList.add("form-check-input");
						banishallowed.id = `banishfield${i}`
						banishallowed.type = "checkbox"
						if (day["banishallowed"] == 1) {
							banishallowed.checked = true;
						}
						row.insertCell(-1).replaceChildren(banishallowed)
						
						var faithfulmessage = document.createElement("input");
						faithfulmessage.classList.add("form-control");
						faithfulmessage.id = `faithfulfield${i}`
						faithfulmessage.value = day["faithfulmessage"]
						row.insertCell(-1).replaceChildren(faithfulmessage)
						
						var traitorsmessage = document.createElement("input");
						traitorsmessage.classList.add("form-control");
						traitorsmessage.id = `traitorsfield${i}`
						traitorsmessage.value = day["traitorsmessage"]
						row.insertCell(-1).replaceChildren(traitorsmessage)

						const submitrow = document.createElement("BUTTON");
						submitrow.type = "button";
						submitrow.classList.add("btn");
						submitrow.classList.add("btn-dark");
						submitrow.textContent = "Submit";
						submitrow.addEventListener("click", () => update_day(day, i));
						row.insertCell(-1).replaceChildren(submitrow)
						
						fragment.appendChild(row);
					}
			)
			tbody.replaceChildren(fragment);
		})
		.catch(err => console.log(err));
};

