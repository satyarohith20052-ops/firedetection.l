
let isAlerting = false;
let audioCtx = new (window.AudioContext || window.webkitAudioContext)();
let oscillator = null;
let gainNode = null;

function playSiren() {
    if (isAlerting) return; // Already playing
    isAlerting = true;

    // Create a siren sound using Web Audio API
    if (audioCtx.state === 'suspended') {
        audioCtx.resume();
    }

    oscillator = audioCtx.createOscillator();
    gainNode = audioCtx.createGain();

    oscillator.type = 'sawtooth';
    oscillator.frequency.value = 500; // Start frequency
    oscillator.connect(gainNode);
    gainNode.connect(audioCtx.destination);

    oscillator.start();

    // Modulate frequency to create siren effect
    let time = audioCtx.currentTime;
    oscillator.frequency.setValueAtTime(500, time);
    oscillator.frequency.linearRampToValueAtTime(1000, time + 0.5);
    oscillator.frequency.linearRampToValueAtTime(500, time + 1.0);

    // Loop the modulation
    const interval = setInterval(() => {
        if (!isAlerting) {
            clearInterval(interval);
            return;
        }
        let t = audioCtx.currentTime;
        oscillator.frequency.setValueAtTime(500, t);
        oscillator.frequency.linearRampToValueAtTime(1000, t + 0.5);
        oscillator.frequency.linearRampToValueAtTime(500, t + 1.0);
    }, 1000);
}

function stopSiren() {
    if (!isAlerting) return;
    isAlerting = false;

    if (oscillator) {
        oscillator.stop();
        oscillator.disconnect();
    }
    if (gainNode) {
        gainNode.disconnect();
    }
}

function startFlash() {
    document.getElementById('alert-overlay').style.animation = "flash 0.5s infinite alternate";
    document.getElementById('alert-overlay').style.opacity = "0.8"; // Make sure it's visible during animation
    document.getElementById('status-text').innerText = "FIRE DETECTED! EVACUATE!";
    document.getElementById('status-text').style.color = "red";
    document.getElementById('status-text').style.fontSize = "2em";
    document.getElementById('status-text').style.fontWeight = "bold";
}

function stopFlash() {
    document.getElementById('alert-overlay').style.animation = "none";
    document.getElementById('alert-overlay').style.opacity = "0";
    document.getElementById('status-text').innerText = "Status: Safe";
    document.getElementById('status-text').style.color = "white";
    document.getElementById('status-text').style.fontSize = "1em";
    document.getElementById('status-text').style.fontWeight = "normal";
}

function startDetection() {
    setInterval(() => {
        fetch('/check_fire')
            .then(response => response.json())
            .then(data => {
                if (data.fire_detected) {
                    if (!isAlerting) {
                        playSiren();
                        startFlash();
                    }
                } else {
                    if (isAlerting) {
                        stopSiren();
                        stopFlash();
                    }
                }
            })
            .catch(error => console.error('Error:', error));
    }, 1000); // Check every second
}
