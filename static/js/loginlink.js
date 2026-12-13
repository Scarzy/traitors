let loginqr = null;

const qr_options = {
	width: 256,
	height: 256,
	type: "svg",                        // or "canvas"
	margin: 8,
	qrOptions: {
		errorCorrectionLevel: "H"       // library default is 'Q'
	},
	dotsOptions: {
		color: "#f38b1c",
		type: "rounded"                 // 'dots', 'classy', 'classy-rounded', 'extra-rounded', 'square'
	},
	cornersSquareOptions: {
		color: "#f38b1c",
		type: "extra-rounded"           // 'dot', 'square', 'extra-rounded' also work
	},
	cornersDotOptions: {
		color: "#f38b1c",
		type: "dot"
	},
	backgroundOptions: {
		color: "#4F0518"                // background colour
	}
};

const get_login_qr_code = function () {
	fetch(`/loginstring`, { method: "GET" })
	.then(res => res.text().then(text => ({ ok: res.ok, text: text })))
	.then(result => {
		if (!result.ok) {
			alert("Could not load QR code.");
			return;
		}
		if (!loginqr) {
			loginqr = new QRCodeStyling({ ...qr_options, data: result.text });
			loginqr.append(document.getElementById('loginqrcode'));
		} else {
			loginqr.update({ data: result.text });
		}
		document.getElementById("logintext").textContent = result.text;
	})
	.catch(err => { console.error("Could not load QR code:", err); alert("Could not load QR code."); });
};

var start_timers = function() {
	setInterval(get_login_qr_code, 30000);
}

