const score_user = function (user, index) {
	const scoreId = `scoreoption-${index}`;
	let score = document.getElementById(scoreId).value;
	fetch(`/scores/`.concat(user["id"]), {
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
	.then(data => console.log(`Updated ${user.name} score by ${score}`, data))
	.catch(err => console.error("Failed to update score:", err));
};

const claim_perk = function (user, index) {
	const perkId = `perkoption-${index}`;
	let perk = document.getElementById(perkId).value;
	fetch(`/userperks/`.concat(user["id"]), {
		method: "PATCH",
		headers: {
			"Content-Type": "application/json"
		},
		body: JSON.stringify({ perk: perk })
	})
	.then(res => {
		if (!res.ok) {
			throw new Error(`Server error: ${res.status}`);
		} else {
			document.getElementById(scoreId).value = 0;
		}
		return res.json();
	})
	.then(data => { console.log(`Claimed ${user.name} perk of ${perk}`, data); get_scores(); })
	.catch(err => console.error("Failed to update score:", err));
};

const give_shield = function (user, index) {
	let perk = "GiveShield";
	fetch(`/userperks/`.concat(user["id"]), {
		method: "PATCH",
		headers: {
			"Content-Type": "application/json"
		},
		body: JSON.stringify({ perk: perk })
	})
	.then(res => {
		if (!res.ok) {
			throw new Error(`Server error: ${res.status}`);
		} else {
			alert(`Given ${user.name} a shield`)
		}
		return res.json();
	})
	.then(data => console.log(`Given ${user.name} a shield`, data))
	.catch(err => console.error("Failed to update score:", err));
};

const insert_shield_buttons = function (cell, index, user) {
	const scoreId = `scoreoption-${index}`;
	
	const div = document.createElement("DIV");
	div.classList.add("mb-3");

	const scorebutton = document.createElement("img");
	scorebutton.src = "images/logo_shield_transparent.png";
	scorebutton.width = 40;
	scorebutton.addEventListener("click", () => give_shield(user, index));

	div.appendChild(scorebutton);
	
	cell.appendChild(div);
};

const insert_score_buttons = function (cell, index, user) {
	const scoreId = `scoreoption-${index}`;
	
	const div = document.createElement("DIV");
	div.classList.add("input-group", "mb-3");

	const scorelabel = document.createElement("LABEL");
	scorelabel.classList.add("input-group-text");
	scorelabel.textContent = "Score";
	scorelabel.setAttribute("for", scoreId);
	
	const scoreselect = document.createElement("SELECT");
	scoreselect.classList.add("form-select");
	scoreselect.id = scoreId;
	for (let i = 100; i >= -100; i = i - 10) {
		var option = document.createElement("OPTION");
		option.text = i;
		option.value = i;
		if (i == 0) {
			option.selected = true;
		}
		scoreselect.add(option);
	}

	const scorebutton = document.createElement("BUTTON");
	scorebutton.type = "button";
	scorebutton.classList.add("btn");
	scorebutton.classList.add("btn-dark");
	scorebutton.textContent = "Submit score";
	scorebutton.addEventListener("click", () => score_user(user, index));

	div.appendChild(scorelabel);
	div.appendChild(scoreselect);
	div.appendChild(scorebutton);
	
	cell.appendChild(div);
};

const insert_perks_buttons = function (cell, index, user) {
	const perkId = `perkoption-${index}`;
	
	const div = document.createElement("DIV");
	div.classList.add("input-group", "mb-3");

	const scorelabel = document.createElement("LABEL");
	scorelabel.classList.add("input-group-text");
	scorelabel.textContent = "Perks";
	scorelabel.setAttribute("for", perkId);
	
	const perkselect = document.createElement("SELECT");
	perkselect.classList.add("form-select");
	perkselect.id = perkId;
	for (let perk of user["perks"]) {
		var option = document.createElement("OPTION");
		option.text = perk;
		option.value = perk;
		perkselect.add(option);
	}

	const perkbutton = document.createElement("BUTTON");
	perkbutton.type = "button";
	perkbutton.classList.add("btn");
	perkbutton.classList.add("btn-dark");
	perkbutton.textContent = "Claim";
	perkbutton.addEventListener("click", () => claim_perk(user, index));

	div.appendChild(scorelabel);
	div.appendChild(perkselect);
	div.appendChild(perkbutton);
	
	cell.appendChild(div);
};

const get_scores = function () {
	fetch("/userperks")
		.then(res => res.json())
		.then(out => {
				const tbody = document.getElementById("userstable");
				const fragment = document.createDocumentFragment();
				out.forEach(
					function (user, i) {
						var row = document.createElement("tr");
						row.classList.add("traitors-font");
						
						var name = document.createElement("h4");
						name.textContent = user["name"];
						name.classList.add("traitors-font");
						row.insertCell(0).replaceChildren(name);
						
						insert_shield_buttons(row.insertCell(-1), i, user);
						
						insert_score_buttons(row.insertCell(-1), i, user);
						
						insert_perks_buttons(row.insertCell(-1), i, user);
						
						fragment.appendChild(row);
					}
			)
			tbody.replaceChildren(fragment);
		})
		.catch(err => console.log(err));
};

