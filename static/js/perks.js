const buy_perk = function (perkid, cost) {
	fetch(`/perkslist`, {
		method: "PATCH",
		headers: {
			"Content-Type": "application/json"
		},
		body: JSON.stringify({ perk: perkid, cost: cost })
	})
	.then(res => {
		if (!res.ok) {
			if (res.status == 400) {
				alert(`You must be able to pay the price`);
			} else {
				throw new Error(`Server error: ${res.status}`);
			}
		}
		return res.json();
	})
	.then(data => console.log(`Updated ${user.name} to ${newRole}`, data))
	.catch(err => console.error("Failed to update role:", err));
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
						name.innerHTML = perk["name"]
						row.insertCell(0).replaceChildren(name)

						var points = document.createElement("h4");
						points.classList.add("traitors-font");
						points.innerHTML = perk["cost"];
						row.insertCell(1).replaceChildren(points);

						var buy = document.createElement("button");
						buy.classList.add("traitors-font");
						buy.type = "button";
						buy.classList.add("btn");
						buy.classList.add("btn-dark");
						buy.innerHTML = "Buy";
						buy.addEventListener("click", () => buy_perk(perk["id"], perk["cost"]));
						row.insertCell(2).replaceChildren(buy);


						fragment.appendChild(row);
					}
			)
			tbody.replaceChildren(fragment);
		})
		.catch(err => console.log(err));
};

