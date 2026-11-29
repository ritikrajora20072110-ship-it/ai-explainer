document.addEventListener("DOMContentLoaded", () => {
    // API base URL helper (supports relative or custom backend host)
    function getApiBaseUrl() {
        return window.API_BASE_URL || localStorage.getItem("API_BASE_URL") || "";
    }
    const canvas = document.getElementById("whiteboardCanvas");
    const ctx = canvas.getContext("2d");
    const stylus = document.getElementById("stylusIndicator");
    const statusText = document.getElementById("canvasStatusText");
    const recognizedTextDisplay = document.getElementById("recognizedTextDisplay");
    const aiMeaningDisplay = document.getElementById("aiMeaningDisplay");
    const sessionLogList = document.getElementById("sessionLogList");
    const btnClearLog = document.getElementById("btnClearLog");
    const canvasMetricsBadge = document.getElementById("canvasMetricsBadge");
    const intentTag = document.getElementById("intentTag");
    const btnToggleMic = document.getElementById("btnToggleMic");
    const micBtnLabel = document.getElementById("micBtnLabel");
    const micBadge = document.getElementById("micBadge");
    const audioWave = document.getElementById("audioWave");
    const manualInput = document.getElementById("manualSpeechInput");
    const btnSendPrompt = document.getElementById("btnSendPrompt");
    const btnClearCanvas = document.getElementById("btnClearCanvas");
    const btnExportImg = document.getElementById("btnExportImg");
    const selectSpeed = document.getElementById("selectSpeed");
    const colorDots = document.querySelectorAll(".color-dot");

    let currentCursor = { x: 80, y: 100 };
    let occupiedRegions = [];
    let currentColor = "black";
    let speedMultiplier = 2.0; // Default to Fast so it draws swiftly!
    let isListening = false;
    let recognition = null;
    let lastProcessedPhrase = "";
    let isDrawing = false;
    let pendingPaths = [];

    // Canvas Background
    function initCanvas() {
        ctx.fillStyle = "#ffffff";
        ctx.fillRect(0, 0, canvas.width, canvas.height);

        // Subtle teacher grid
        ctx.strokeStyle = "#f3f4f8";
        ctx.lineWidth = 1;
        const gridSize = 40;
        for (let x = 0; x < canvas.width; x += gridSize) {
            ctx.beginPath();
            ctx.moveTo(x, 0);
            ctx.lineTo(x, canvas.height);
            ctx.stroke();
        }
        for (let y = 0; y < canvas.height; y += gridSize) {
            ctx.beginPath();
            ctx.moveTo(0, y);
            ctx.lineTo(canvas.width, y);
            ctx.stroke();
        }

        // Faint watermark
        ctx.fillStyle = "rgba(100, 100, 120, 0.04)";
        ctx.font = "bold 120px sans-serif";
        ctx.textAlign = "center";
        ctx.fillText("PhysicsWallah", canvas.width / 2, canvas.height / 2 + 40);
    }
    initCanvas();

    // Color Selection
    colorDots.forEach((dot) => {
        dot.addEventListener("click", () => {
            colorDots.forEach((d) => d.classList.remove("active"));
            dot.classList.add("active");
            currentColor = dot.dataset.color;
        });
    });

    selectSpeed.addEventListener("change", (e) => {
        speedMultiplier = parseFloat(e.target.value);
    });

    // Clear canvas
    btnClearCanvas.addEventListener("click", () => {
        pendingPaths = [];
        isDrawing = false;
        stylus.style.display = "none";
        currentCursor = { x: 80, y: 100 };
        occupiedRegions = [];
        initCanvas();
        statusText.textContent = "Canvas cleared & coordinates reset.";
        if (canvasMetricsBadge) {
            canvasMetricsBadge.textContent = "🟢 Space: 100% Free (0 Items)";
        }
        if (typeof ClientWhiteboardAI !== "undefined") {
            ClientWhiteboardAI.reset();
        }
        fetch(`${getApiBaseUrl()}/api/live/parse-intent`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ text: "clear", cursor_x: 100, cursor_y: 100, occupied_regions: [] }),
        }).catch(() => {});
    });

    // Export image
    btnExportImg.addEventListener("click", () => {
        const link = document.createElement("a");
        link.download = "pw_whiteboard_drawing.png";
        link.href = canvas.toDataURL("image/png");
        link.click();
    });

    // Rapid Drawing Queue Processor
    async function executeDrawingBatch(paths) {
        if (!paths || paths.length === 0) return;

        // If Instant mode (4x) selected, draw immediately without frame delays
        if (speedMultiplier >= 4.0) {
            for (const stroke of paths) {
                renderFullStroke(stroke);
            }
            stylus.style.display = "none";
            statusText.textContent = "Drawn instantly.";
            return;
        }

        // Fast progressive rendering
        pendingPaths.push(...paths);
        if (isDrawing) return;
        isDrawing = true;

        while (pendingPaths.length > 0) {
            const stroke = pendingPaths.shift();
            await animateSingleStroke(stroke);
        }

        isDrawing = false;
        stylus.style.display = "none";
        statusText.textContent = "Drawing complete.";
    }

    function renderFullStroke(stroke) {
        const pts = stroke.points;
        if (!pts || pts.length === 0) return;

        const rgb = stroke.color || [30, 30, 35];
        ctx.strokeStyle = `rgb(${rgb[0]}, ${rgb[1]}, ${rgb[2]})`;
        ctx.fillStyle = `rgb(${rgb[0]}, ${rgb[1]}, ${rgb[2]})`;
        ctx.lineWidth = stroke.width || 3.5;
        ctx.lineCap = "round";
        ctx.lineJoin = "round";

        ctx.beginPath();
        ctx.moveTo(pts[0].x, pts[0].y);
        for (let i = 1; i < pts.length; i++) {
            ctx.lineTo(pts[i].x, pts[i].y);
        }
        ctx.stroke();
    }

    function animateSingleStroke(stroke) {
        return new Promise((resolve) => {
            const pts = stroke.points;
            if (!pts || pts.length < 2) {
                if (pts && pts.length === 1) {
                    renderFullStroke(stroke);
                }
                return resolve();
            }

            const rgb = stroke.color || [30, 30, 35];
            const strokeColor = `rgb(${rgb[0]}, ${rgb[1]}, ${rgb[2]})`;
            const lineWidth = stroke.width || 3.5;

            // Swift duration: 30ms to 120ms per stroke
            const sStart = (typeof stroke.start_time === "number" && !isNaN(stroke.start_time)) ? stroke.start_time : 0.0;
            const sEnd = (typeof stroke.end_time === "number" && !isNaN(stroke.end_time)) ? stroke.end_time : (sStart + 0.2);
            const rawDuration = Math.max(0.04, (sEnd - sStart) || 0.15);
            const durationMs = Math.max(25, (rawDuration * 1000) / (speedMultiplier * 2.5));
            const startTime = performance.now();

            let lastDrawnIdx = 0;
            stylus.style.display = "block";

            ctx.strokeStyle = strokeColor;
            ctx.fillStyle = strokeColor;
            ctx.lineWidth = lineWidth;
            ctx.lineCap = "round";
            ctx.lineJoin = "round";

            function step(now) {
                const elapsed = now - startTime;
                const progress = Math.min(1.0, elapsed / durationMs);
                const targetIdx = Math.floor(progress * (pts.length - 1));

                // Draw incremental segments directly onto canvas
                if (targetIdx > lastDrawnIdx) {
                    ctx.beginPath();
                    ctx.moveTo(pts[lastDrawnIdx].x, pts[lastDrawnIdx].y);
                    for (let i = lastDrawnIdx + 1; i <= targetIdx; i++) {
                        ctx.lineTo(pts[i].x, pts[i].y);
                    }
                    ctx.stroke();
                    lastDrawnIdx = targetIdx;
                }

                // Update stylus indicator position directly
                const activePt = pts[targetIdx] || pts[pts.length - 1];
                updateStylusPosition(activePt.x, activePt.y);

                if (progress < 1.0) {
                    requestAnimationFrame(step);
                } else {
                    // Ensure final point connected
                    if (lastDrawnIdx < pts.length - 1) {
                        ctx.beginPath();
                        ctx.moveTo(pts[lastDrawnIdx].x, pts[lastDrawnIdx].y);
                        ctx.lineTo(pts[pts.length - 1].x, pts[pts.length - 1].y);
                        ctx.stroke();
                    }
                    resolve();
                }
            }

            requestAnimationFrame(step);
        });
    }

    function updateStylusPosition(canvasX, canvasY) {
        const rect = canvas.getBoundingClientRect();
        const scaleX = rect.width / canvas.width;
        const scaleY = rect.height / canvas.height;
        stylus.style.left = `${(canvasX * scaleX) + rect.left - canvas.parentElement.getBoundingClientRect().left}px`;
        stylus.style.top = `${(canvasY * scaleY) + rect.top - canvas.parentElement.getBoundingClientRect().top}px`;
    }

    function addSessionLogItem(spoken, meaning, intent) {
        if (!sessionLogList) return;
        const emptyState = sessionLogList.querySelector(".log-empty-state");
        if (emptyState) emptyState.remove();

        const now = new Date();
        const timeStr = now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
        const item = document.createElement("div");
        item.className = "session-log-item";
        item.innerHTML = `
            <div class="log-item-header">
                <span class="log-item-time">${timeStr}</span>
                <span class="log-item-intent">${escapeHtml(intent || "action")}</span>
            </div>
            <div class="log-item-speech">"${escapeHtml(spoken)}"</div>
            <div class="log-item-meaning">🧠 ${escapeHtml(meaning || "Processed")}</div>
        `;
        sessionLogList.prepend(item);
    }

    if (btnClearLog) {
        btnClearLog.addEventListener("click", () => {
            sessionLogList.innerHTML = `<div class="log-empty-state">No speech events yet. Speak into the mic to start live stream.</div>`;
        });
    }

    // Call Parse Speech & Draw Instantly
    async function sendSpeechIntent(spokenText) {
        if (!spokenText || !spokenText.trim()) return;

        const cleanText = spokenText.trim();
        recognizedTextDisplay.innerHTML = `"${escapeHtml(cleanText)}"`;
        if (aiMeaningDisplay) {
            aiMeaningDisplay.innerHTML = `<span style="color: #60a5fa; font-style: italic;">Analyzing teacher meaning with AI...</span>`;
        }
        statusText.textContent = `Analyzing educational meaning: "${cleanText}"...`;

        try {
            let data = null;
            const isStaticHost = window.location.hostname.endsWith("github.io") || window.location.protocol === "file:";

            // If on GitHub Pages without a custom API URL, execute instantly via ClientWhiteboardAI
            if (!isStaticHost || getApiBaseUrl()) {
                try {
                    let fetchOpts = {
                        method: "POST",
                        headers: { "Content-Type": "application/json" },
                        body: JSON.stringify({
                            text: cleanText,
                            cursor_x: currentCursor.x,
                            cursor_y: currentCursor.y,
                            color: currentColor,
                            scale: 1.0,
                            occupied_regions: occupiedRegions,
                        }),
                    };
                    if (typeof AbortSignal !== "undefined" && typeof AbortSignal.timeout === "function") {
                        fetchOpts.signal = AbortSignal.timeout(2500);
                    }
                    const resp = await fetch(`${getApiBaseUrl()}/api/live/parse-intent`, fetchOpts);
                    if (resp.ok) {
                        data = await resp.json();
                    }
                } catch (fetchErr) {
                    console.log("Backend offline or unreachable, switching to ClientWhiteboardAI:", fetchErr.message);
                }
            }

            // Seamless Client-Side AI Engine fallback for GitHub Pages / static hosting
            if (!data && typeof ClientWhiteboardAI !== "undefined") {
                data = ClientWhiteboardAI.processUtterance(cleanText, currentCursor, currentColor, occupiedRegions);
            }

            if (!data) {
                statusText.textContent = "AI engine initialization failed.";
                return;
            }
            intentTag.textContent = data.intent || "recognized";

            if (data.meaning && aiMeaningDisplay) {
                aiMeaningDisplay.innerHTML = escapeHtml(data.meaning);
            }

            if (data.normalized_math) {
                recognizedTextDisplay.innerHTML = `"${escapeHtml(cleanText)}"<br><span style="color: #60a5fa; font-weight: 600; font-family: var(--font-mono); font-size: 14px;">➔ ${escapeHtml(data.normalized_math)}</span>`;
            }

            // Update tracked coordinates and area left metrics
            if (data.occupied_regions) {
                occupiedRegions = data.occupied_regions;
            }

            if (canvasMetricsBadge && data.canvas_metrics) {
                const freeP = data.canvas_metrics.free_area_percent ?? 100;
                const count = data.canvas_metrics.total_items ?? occupiedRegions.length;
                const dot = freeP > 50 ? "🟢" : (freeP > 20 ? "🟡" : "🔴");
                canvasMetricsBadge.textContent = `${dot} Space: ${freeP}% Free (${count} Items)`;
            }

            addSessionLogItem(cleanText, data.meaning || data.feedback, data.intent);

            if (data.intent === "clear") {
                pendingPaths = [];
                isDrawing = false;
                stylus.style.display = "none";
                currentCursor = { x: 80, y: 100 };
                occupiedRegions = [];
                initCanvas();
                statusText.textContent = data.feedback || "Canvas cleared & coordinates reset.";
                if (canvasMetricsBadge) {
                    canvasMetricsBadge.textContent = "🟢 Space: 100% Free (0 Items)";
                }
                return;
            }

            if (data.paths && data.paths.length > 0) {
                statusText.textContent = data.feedback || "Drawing on canvas...";
                if (data.next_cursor) {
                    currentCursor = { x: data.next_cursor[0], y: data.next_cursor[1] };
                    if (currentCursor.y > canvas.height - 180) {
                        currentCursor = { x: Math.min(canvas.width - 450, currentCursor.x + 400), y: 100 };
                    }
                }
                executeDrawingBatch(data.paths);
            } else if (data.intent === "speech_narration") {
                statusText.textContent = data.feedback || "Teacher verbal explanation (Whiteboard kept clean).";
            }
        } catch (err) {
            console.error("Parse speech error:", err);
            statusText.textContent = `Error: ${err.message}`;
        }
    }

    // Speech Recognition Setup with Real-Time Interim Results
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (SpeechRecognition) {
        recognition = new SpeechRecognition();
        recognition.continuous = true;
        recognition.interimResults = true; // CRITICAL: detect immediately while speaking!
        recognition.lang = "en-IN"; // Supports English and Hinglish

        recognition.onstart = () => {
            isListening = true;
            btnToggleMic.classList.add("listening");
            micBtnLabel.textContent = "Listening Live...";
            micBadge.className = "status-badge badge-active";
            micBadge.textContent = "● Mic Active (Speak Now)";
            audioWave.classList.add("active");
            statusText.textContent = "Listening live... Speak any formula or diagram command!";
        };

        recognition.onresult = (event) => {
            let interimTranscript = "";
            let finalTranscript = "";

            for (let i = event.resultIndex; i < event.results.length; ++i) {
                if (event.results[i].isFinal) {
                    finalTranscript += event.results[i][0].transcript;
                } else {
                    interimTranscript += event.results[i][0].transcript;
                }
            }

            const currentSpoken = (finalTranscript || interimTranscript).trim();
            if (currentSpoken && currentSpoken !== lastProcessedPhrase) {
                recognizedTextDisplay.innerHTML = `<strong>Speaking:</strong> "${escapeHtml(currentSpoken)}"`;

                // If final, or if interim contains an explicit command keyword, trigger instantly!
                const lower = currentSpoken.toLowerCase();
                const hasInstantKeyword = [
                    "distance", "formula", "diagram", "triangle", "circle", "arrow",
                    "box", "option c", "clear", "tribhuj", "vrit", "velocity"
                ].some((k) => lower.includes(k));

                if (finalTranscript || (hasInstantKeyword && currentSpoken.length > 6)) {
                    lastProcessedPhrase = currentSpoken;
                    sendSpeechIntent(currentSpoken);
                }
            }
        };

        recognition.onerror = (e) => {
            console.warn("Speech recognition notice:", e.error);
            if (e.error === "not-allowed" || e.error === "permission-denied") {
                micBadge.className = "status-badge badge-idle";
                micBadge.textContent = "Mic Permission Blocked";
                statusText.textContent = "Microphone access blocked. Please allow mic in browser settings, or click sample chips below.";
                stopMicUI();
            }
        };

        recognition.onend = () => {
            if (isListening) {
                try { recognition.start(); } catch (_) {}
            } else {
                stopMicUI();
            }
        };
    } else {
        micBadge.textContent = "Browser STT Unavailable";
        statusText.textContent = "Web Speech API not native in this browser. Use the sample buttons or type below!";
    }

    function stopMicUI() {
        isListening = false;
        btnToggleMic.classList.remove("listening");
        micBtnLabel.textContent = "Click & Speak";
        micBadge.className = "status-badge badge-idle";
        micBadge.textContent = "Mic Standby";
        audioWave.classList.remove("active");
    }

    btnToggleMic.addEventListener("click", () => {
        if (!recognition) {
            alert("Web Speech API is not supported in this browser. You can click any sample chip or type prompts directly!");
            return;
        }

        if (isListening) {
            isListening = false;
            recognition.stop();
            stopMicUI();
            statusText.textContent = "Microphone paused.";
        } else {
            try {
                lastProcessedPhrase = "";
                recognition.start();
            } catch (err) {
                console.error("Start mic error:", err);
            }
        }
    });

    // Spacebar to toggle mic (Teacher Convenience Shortcut)
    document.addEventListener("keydown", (e) => {
        if (e.code === "Space" && document.activeElement !== manualInput) {
            e.preventDefault();
            btnToggleMic.click();
        }
    });

    // Manual input box
    btnSendPrompt.addEventListener("click", () => {
        const val = manualInput.value.trim();
        if (val) {
            sendSpeechIntent(val);
            manualInput.value = "";
        }
    });

    manualInput.addEventListener("keydown", (e) => {
        if (e.key === "Enter") {
            btnSendPrompt.click();
        }
    });

    function escapeHtml(str) {
        return str.replace(/[&<>'"]/g, 
            tag => ({
                '&': '&amp;',
                '<': '&lt;',
                '>': '&gt;',
                "'": '&#39;',
                '"': '&quot;'
            }[tag] || tag)
        );
    }
});
