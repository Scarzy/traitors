const recovery_qr_options = {
	width: 256,
	height: 256,
	type: "svg",
	margin: 8,
	qrOptions: {
		errorCorrectionLevel: "H"
	},
	dotsOptions: {
		color: "#f38b1c",
		type: "rounded"
	},
	cornersSquareOptions: {
		color: "#f38b1c",
		type: "extra-rounded"
	},
	cornersDotOptions: {
		color: "#f38b1c",
		type: "dot"
	},
	backgroundOptions: {
		color: "#4F0518"
	}
};

const get_recovery_qr_code = function (playerId) {
	fetch(`/recoverystring/${playerId}`, { method: "GET" })
	.then(res => res.text().then(text => ({ ok: res.ok, text: text })))
	.then(result => {
		if (!result.ok) {
			alert(result.text && !result.text.startsWith("<") ? result.text : "Could not create the recovery link.");
			return;
		}
		const qr = new QRCodeStyling({ ...recovery_qr_options, data: result.text });
		qr.append(document.getElementById("recoveryqrcode"));
		document.getElementById("recoverytext").textContent = result.text;
	})
	.catch(err => { console.error("Could not create the recovery link:", err); alert("Could not create the recovery link."); });
};
