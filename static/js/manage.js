const update_role = function (user, newRole) {
	fetch(`/users/`.concat(user["id"]), {
		method: "PATCH",
		headers: {
			"Content-Type": "application/json"
		},
		body: JSON.stringify({ role: newRole })
	})
	.then(res => {
		if (!res.ok) throw new Error(`Server error: ${res.status}`);
		return res.json();
	})
	.then(data => console.log(`Updated ${user.name} to ${newRole}`, data))
	.catch(err => console.error("Failed to update role:", err));
};

const score_user = function (user, index) {
	const scoreId = `scoreoption-${index}`;
	let score = document.getElementById(scoreId).value;
	fetch(`/action/`.concat(user["id"]), {
		method: "PATCH",
		headers: {
			"Content-Type": "application/json"
		},
		body: JSON.stringify({ action: "score", score: score })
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
		console.log(`Updated ${user.name} score by ${score}`, data);
		alert(`Updated score for ${user.name}`);
	})
	.catch(err => { console.error("Failed to update score:", err); alert("Failed to update score"); });
};

const perform_action = function (user, action) {
	fetch(`/action/`.concat(user["id"]), {
		method: "PATCH",
		headers: {
			"Content-Type": "application/json"
		},
		body: JSON.stringify({ action: action })
	})
	.then(res => {
		if (!res.ok) throw new Error(`Server error: ${res.status}`);
		return res.json();
	})
	.then(data => {
		console.log(`Updated ${user.name} to ${action}`, data);
		alert(`Performed action ${action} on ${user.name}`);
	})
	.catch(err => { console.error("Failed to perform action:", err); alert(`Action ${action} failed`); });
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
			// The server explains refusals (cooldown, no 'next' day); anything HTML-looking is a generic error.
			alert(result.text && !result.text.startsWith("<") ? result.text : "The day could not be rolled. Nothing was changed.");
			return;
		}
		console.log(`Performed action ${action}`);
		alert(`Performed action ${action}`);
		get_users();
	})
	.catch(err => { console.error("Failed to perform action:", err); alert("The day could not be rolled."); });
};

const add_major_action_listeners = function () {
	document.getElementById("dayturnover").addEventListener("click", () => perform_major_action("dayturnover"));
};

const insert_roles_buttons = function (cell, index, user) {
	const faithfulId = `faithfuloption-${index}`;
	const traitorId = `traitoroption-${index}`;
	
	const div = document.createElement("DIV");
	div.classList.add("input-group", "mb-3");
	
	const faithfulbutton = document.createElement("INPUT");
	faithfulbutton.type = "radio";
	faithfulbutton.classList.add("btn-check");
	faithfulbutton.name = `options-${index}`;
	faithfulbutton.id = faithfulId;
	faithfulbutton.setAttribute("autocomplete", "off");
	faithfulbutton.checked = (user.role === "faithful");
	faithfulbutton.addEventListener("change", () => update_role(user, "faithful"));

	const faithfullabel = document.createElement("LABEL");
	faithfullabel.classList.add("btn", "btn-outline-secondary");
	faithfullabel.textContent = "Faithful";
	faithfullabel.setAttribute("for", faithfulId);

	const traitorbutton = document.createElement("INPUT");
	traitorbutton.type = "radio";
	traitorbutton.classList.add("btn-check");
	traitorbutton.name = `options-${index}`;
	traitorbutton.id = traitorId;
	traitorbutton.setAttribute("autocomplete", "off");
	traitorbutton.checked = (user.role === "traitor");
	traitorbutton.addEventListener("change", () => update_role(user, "traitor"));

	const traitorlabel = document.createElement("LABEL");
	traitorlabel.classList.add("btn", "btn-outline-secondary");
	traitorlabel.textContent = "Traitor";
	traitorlabel.setAttribute("for", traitorId);

	div.appendChild(faithfulbutton);
	div.appendChild(faithfullabel);
	div.appendChild(traitorbutton);
	div.appendChild(traitorlabel);
	
	cell.appendChild(div);
};

const insert_action_buttons = function (cell, index, user) {
	const murderId = `murderoption-${index}`;
	const recruitId = `recruitoption-${index}`;
	const banishId = `banishoption-${index}`;
	const clearshieldId = `clearshieldoption-${index}`;
	const scoreId = `scoreoption-${index}`;
	
	const div = document.createElement("DIV");
	div.classList.add("input-group", "mb-3");

	const murderbutton = document.createElement("BUTTON");
	murderbutton.type = "button";
	murderbutton.classList.add("btn");
	murderbutton.classList.add("btn-danger");
	murderbutton.id = murderId;
	murderbutton.textContent = "Murder";
	murderbutton.addEventListener("click", () => perform_action(user, "murder"));

	const recruitbutton = document.createElement("BUTTON");
	recruitbutton.type = "button";
	recruitbutton.classList.add("btn");
	recruitbutton.classList.add("btn-warning");
	recruitbutton.id = recruitId;
	recruitbutton.textContent = "Recruit";
	recruitbutton.addEventListener("click", () => perform_action(user, "recruit"));

	const banishbutton = document.createElement("BUTTON");
	banishbutton.type = "button";
	banishbutton.classList.add("btn");
	banishbutton.classList.add("btn-dark");
	banishbutton.id = banishId;
	banishbutton.textContent = "Banish";
	banishbutton.addEventListener("click", () => perform_action(user, "banish"));

	const clearshieldbutton = document.createElement("BUTTON");
	clearshieldbutton.type = "button";
	clearshieldbutton.classList.add("btn");
	clearshieldbutton.classList.add("btn-info");
	clearshieldbutton.id = clearshieldId;
	clearshieldbutton.textContent = "Remove Shield";
	clearshieldbutton.addEventListener("click", () => perform_action(user, "clearshield"));

	const linkbutton = document.createElement("BUTTON");
	linkbutton.type = "button";
	linkbutton.classList.add("btn");
	linkbutton.classList.add("btn-secondary");
	linkbutton.textContent = "Login link";
	linkbutton.addEventListener("click", () => window.open(`/recoverylink/${user["id"]}`, "_blank", "noopener"));

	div.appendChild(murderbutton);
	div.appendChild(recruitbutton);
	div.appendChild(banishbutton);
	div.appendChild(clearshieldbutton);
	div.appendChild(linkbutton);
	
	cell.appendChild(div);
};

const get_users = function () {
	fetch("/users")
		.then(res => res.json())
		.then(out => {
				const tbody = document.getElementById("userstable");
				const fragment = document.createDocumentFragment();
				out.forEach(
					function (user, i) {
						var row = document.createElement("tr");
						row.classList.add("traitors-font");
						
						var name = document.createElement("h4");
						name.classList.add("traitors-font");
						name.textContent = user["name"]
						row.insertCell(0).replaceChildren(name)
						
						insert_roles_buttons(row.insertCell(1), i, user);
						insert_action_buttons(row.insertCell(2), i, user);
						fragment.appendChild(row);
					}
			)
			tbody.replaceChildren(fragment);
		})
		.catch(err => console.log(err));
};

