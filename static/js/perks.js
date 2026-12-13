const buy_perk = function (perkid, cost, specialid=null) {
	fetch(`/perkslist`, {
		method: "PATCH",
		headers: {
			"Content-Type": "application/json"
		},
		body: JSON.stringify({ perk: perkid, cost: Number(cost), specialid: Number(specialid) })
	})
	.then(res => res.text().then(text => ({ ok: res.ok, status: res.status, text: text })))
	.then(result => {
		if (!result.ok) {
			// Show the server's reason for plain-text refusals; anything HTML-looking is a generic error.
			alert(result.status == 400 && result.text && !result.text.startsWith("<") ? result.text : "The purchase failed");
			return;
		}
		alert("Purchase complete");
	})
	.catch(err => { console.error("Failed to buy perk:", err); alert("The purchase failed"); });
};

const get_perks = function () {
	fetch("/perkslist")
		.then(res => res.json())
		.then(out => {
				const tbody = document.getElementById("perkstable");
				const fragment = document.createDocumentFragment();
				out.forEach(
					function (perk, i) {
						var row = document.createElement("tr");
						row.classList.add("traitors-font");
						
						var name = document.createElement("h4");
						name.classList.add("traitors-font");
						name.textContent = perk["name"]
						row.insertCell(0).replaceChildren(name)

						let pointsinput = null;
						let choiceinput = null;

						if (perk["cost"] > 0) {
							var points = document.createElement("h4");
							points.classList.add("traitors-font");
							points.textContent = perk["cost"];
							row.insertCell(1).replaceChildren(points);
						} else {
							const div = document.createElement("DIV");
							div.classList.add("input-group", "mx-auto", "stepper-group");
							div.style = "max-width: 300px"

							choiceinput = document.createElement("SELECT");
							choiceinput.classList.add("form-select");
							choiceinput.id = "activityselect";
							fetch(`/activities`)
							.then(activityres => activityres.json())
							.then(activityout => {
								activityout.forEach(function (activity) {
									if (activity["slotid"] == null) {
										var option = document.createElement("OPTION");
										option.text = activity["activityname"];
										option.value = activity["activityid"];
										choiceinput.add(option);
									}
								})
							})
							.catch(err => console.error("Failed to update score:", err));
						
							const downbutton = document.createElement("BUTTON");
							downbutton.classList.add("btn", "btn-outline-secondary");
							downbutton.setAttribute("type", "button");
							downbutton.setAttribute("data-step", "down");
							downbutton.setAttribute("aria-label", "Decrease");
							downbutton.textContent = "-"

							pointsinput = document.createElement("input");
							pointsinput.classList.add("traitors-font", "form-control", "text-center", "number-wheel");
							pointsinput.setAttribute("type", "number");
							pointsinput.setAttribute("value", "0");
							pointsinput.setAttribute("min", "0");
							pointsinput.setAttribute("max", "10000");
							pointsinput.setAttribute("step", "10");
							pointsinput.inputMode = "numeric";
						
							const upbutton = document.createElement("BUTTON");
							upbutton.classList.add("btn", "btn-outline-secondary");
							upbutton.setAttribute("type", "button");
							upbutton.setAttribute("data-step", "up");
							upbutton.setAttribute("aria-label", "Increase");
							upbutton.textContent = "+"

							downbutton.addEventListener("click", () => {
								pointsinput.stepDown();
								pointsinput.dispatchEvent(new Event("change", { bubbles: true }));
							});

							upbutton.addEventListener("click", () => {
								pointsinput.stepUp();
								pointsinput.dispatchEvent(new Event("change", { bubbles: true }));
							});

							pointsinput.addEventListener("wheel", (e) => {
								e.preventDefault();
								e.deltaY < 0 ? pointsinput.stepUp() : pointsinput.stepDown();
								pointsinput.dispatchEvent(new Event("change", { bubbles: true }));
							}, { passive: false });
						
							div.appendChild(choiceinput);
							div.appendChild(downbutton);
							div.appendChild(pointsinput);
							div.appendChild(upbutton);
							
							row.insertCell(1).replaceChildren(div);
						}

						var buy = document.createElement("button");
						buy.classList.add("traitors-font");
						buy.type = "button";
						buy.classList.add("btn");
						buy.classList.add("btn-dark");
						buy.textContent = "Buy";
						buy.addEventListener("click", () => buy_perk(perk["id"], pointsinput ? pointsinput.value : perk["cost"], choiceinput ? choiceinput.value : null));
						row.insertCell(2).replaceChildren(buy);


						fragment.appendChild(row);
					}
			)
			tbody.replaceChildren(fragment);
		})
		.catch(err => console.log(err));
};

