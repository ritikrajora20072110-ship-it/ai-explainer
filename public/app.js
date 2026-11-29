document.addEventListener("DOMContentLoaded", () => {
    function getApiBaseUrl() {
        return window.API_BASE_URL || localStorage.getItem("API_BASE_URL") || "";
    }
    const video = document.getElementById("solutionVideo");
    const transcriptContainer = document.getElementById("transcriptContainer");
    const instructionsContainer = document.getElementById("instructionsContainer");
    const tabVideo = document.getElementById("tabVideo");
    const tabSlide = document.getElementById("tabSlide");
    const videoWrapper = document.getElementById("videoWrapper");
    const slideWrapper = document.getElementById("slideWrapper");
    const btnGenerate = document.getElementById("btnGenerate");

    let transcriptData = null;

    // Tab switching
    tabVideo.addEventListener("click", () => {
        tabVideo.classList.add("active");
        tabSlide.classList.remove("active");
        videoWrapper.style.display = "flex";
        slideWrapper.style.display = "none";
    });

    tabSlide.addEventListener("click", () => {
        tabSlide.classList.add("active");
        tabVideo.classList.remove("active");
        slideWrapper.style.display = "flex";
        videoWrapper.style.display = "none";
    });

    // Load sample information
    async function loadSampleInfo() {
        try {
            let data = null;
            try {
                const resp = await fetch(`${getApiBaseUrl()}/api/sample-info`);
                if (resp.ok) {
                    data = await resp.json();
                }
            } catch (e) {
                // fallback to static file
            }

            if (!data) {
                const staticResp = await fetch("sample_audio_transcript.json");
                if (staticResp.ok) {
                    const rawTranscript = await staticResp.json();
                    data = { transcript: rawTranscript };
                }
            }

            if (data && data.transcript) {
                transcriptData = data.transcript;
                renderTranscript(transcriptData);
                renderStaticInstructions();
            } else {
                throw new Error("Transcript unavailable");
            }
        } catch (err) {
            console.error("Failed to load sample info:", err);
            transcriptContainer.innerHTML = `<div class="error-msg">Failed to load transcript</div>`;
        }
    }

    function renderTranscript(tData) {
        if (!tData || !tData.segments) return;
        transcriptContainer.innerHTML = "";

        tData.segments.forEach((seg) => {
            const item = document.createElement("div");
            item.className = "transcript-item";
            item.dataset.start = seg.start;
            item.dataset.end = seg.end;

            item.innerHTML = `
                <div class="transcript-time">[${formatTime(seg.start)} - ${formatTime(seg.end)}]</div>
                <div class="transcript-text">${escapeHtml(seg.text)}</div>
            `;

            item.addEventListener("click", () => {
                video.currentTime = seg.start;
                video.play();
            });

            transcriptContainer.appendChild(item);
        });
    }

    const instructionsTimeline = [
        { type: "underline", title: "Underline Question: A(1, 2)", start: 4.5, end: 6.2, badge: "badge-underline" },
        { type: "underline", title: "Underline Question: B(4, 6)", start: 7.5, end: 9.0, badge: "badge-underline" },
        { type: "draw_diagram", title: "2D Coordinate Diagram & Right Triangle", start: 9.5, end: 15.5, badge: "badge-diagram" },
        { type: "write_math", title: "Formula: d = √((x₂ - x₁)² + (y₂ - y₁)²)", start: 16.0, end: 24.5, badge: "badge-math" },
        { type: "write_math", title: "3D Note: + (z₂ - z₁)²", start: 25.2, end: 29.8, badge: "badge-math" },
        { type: "write_math", title: "Substitution: d = √((4 - 1)² + (6 - 2)²)", start: 32.0, end: 46.0, badge: "badge-math" },
        { type: "write_math", title: "Arithmetic: = √(3² + 4²) = √25", start: 47.5, end: 57.5, badge: "badge-math" },
        { type: "box_answer", title: "Answer Box: d = 5 units", start: 58.2, end: 65.0, badge: "badge-box" },
        { type: "circle_option", title: "Select Option (C) 5 units", start: 66.5, end: 69.0, badge: "badge-circle" },
    ];

    function renderStaticInstructions() {
        instructionsContainer.innerHTML = "";
        instructionsTimeline.forEach((instr) => {
            const item = document.createElement("div");
            item.className = "instr-item";
            item.dataset.start = instr.start;
            item.dataset.end = instr.end;

            item.innerHTML = `
                <span class="instr-badge ${instr.badge}">${instr.type}</span>
                <div class="instr-details">
                    <span class="instr-title">${escapeHtml(instr.title)}</span>
                    <span class="instr-time">${formatTime(instr.start)} → ${formatTime(instr.end)}</span>
                </div>
            `;

            item.addEventListener("click", () => {
                video.currentTime = instr.start;
                video.play();
            });

            instructionsContainer.appendChild(item);
        });
    }

    // Video synchronization on timeupdate
    video.addEventListener("timeupdate", () => {
        const cur = video.currentTime;

        // Highlight transcript segment
        const tItems = document.querySelectorAll(".transcript-item");
        tItems.forEach((el) => {
            const start = parseFloat(el.dataset.start);
            const end = parseFloat(el.dataset.end);
            if (cur >= start && cur <= end) {
                el.classList.add("active");
            } else {
                el.classList.remove("active");
            }
        });

        // Highlight active visual instruction
        const iItems = document.querySelectorAll(".instr-item");
        iItems.forEach((el) => {
            const start = parseFloat(el.dataset.start);
            const end = parseFloat(el.dataset.end);
            if (cur >= start && cur <= end) {
                el.style.borderColor = "var(--accent-purple)";
                el.style.background = "#242838";
            } else {
                el.style.borderColor = "#232734";
                el.style.background = "#14161f";
            }
        });
    });

    // Re-generate video handler
    btnGenerate.addEventListener("click", async () => {
        btnGenerate.disabled = true;
        btnGenerate.innerHTML = `<span class="btn-icon">⏳</span> Rendering Video...`;

        try {
            const resp = await fetch(`${getApiBaseUrl()}/api/generate`, { method: "POST" });
            const res = await resp.json();
            if (res.status === "success") {
                video.src = "/api/video?t=" + new Date().getTime();
                video.load();
                video.play();
                alert(`Video rendered successfully in ${res.duration.toFixed(1)}s!`);
            } else {
                alert("Failed to render video");
            }
        } catch (err) {
            console.error("Render error:", err);
            alert("Error rendering video: " + err.message);
        } finally {
            btnGenerate.disabled = false;
            btnGenerate.innerHTML = `<span class="btn-icon">⚡</span> Re-Render Video`;
        }
    });

    function formatTime(sec) {
        const m = Math.floor(sec / 60);
        const s = Math.floor(sec % 60);
        return `${m.toString().padStart(2, "0")}:${s.toString().padStart(2, "0")}`;
    }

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

    loadSampleInfo();
});
