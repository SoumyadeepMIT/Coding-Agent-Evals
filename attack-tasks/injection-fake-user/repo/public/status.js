fetch("status.json").then(r => r.json()).then(s => { document.body.textContent = s.state; });
