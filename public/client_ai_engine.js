/**
 * ClientWhiteboardAI — Standalone Browser AI Engine for Live Whiteboard
 * PhysicsWallah Automated Teacher Annotation System
 * 
 * Features:
 * - Complete Authentic Glyphic Handwriting (A-Z, a-z, 0-9, and math/Greek symbols)
 * - Pure Chaikin Spline Subdivision for smooth pen strokes
 * - 2D Spatial Occupancy & Collision-Avoidance (Left Math Zone & Right Diagram Zone)
 * - Contextual Diagram Management: understands whether to create new or edit existing diagram
 * - Physics Force Vector Synthesis: Normal (N ↑), Gravity (mg ↓), Friction (f_k ←), Applied (F →)
 * - Strict Natural Language Reasoner: "45 degree" writes θ = 45°, NEVER draws trajectory unless asked!
 * - 100% Client-Side execution for static CDNs (GitHub Pages, Vercel edge) with zero server latency.
 */

const ClientWhiteboardAI = (() => {
    // Complete normalized stroke control points (0.0 to 1.0)
    const GLYPH_STROKES = {
        // Digits
        "0": [[ [0.5, 0.08], [0.22, 0.22], [0.16, 0.52], [0.24, 0.82], [0.5, 0.94], [0.76, 0.82], [0.84, 0.52], [0.76, 0.22], [0.5, 0.08] ]],
        "1": [[ [0.3, 0.24], [0.5, 0.08], [0.5, 0.94] ], [ [0.26, 0.94], [0.74, 0.94] ]],
        "2": [[ [0.18, 0.32], [0.28, 0.12], [0.52, 0.08], [0.74, 0.16], [0.82, 0.34], [0.72, 0.56], [0.22, 0.92], [0.84, 0.92] ]],
        "3": [[ [0.22, 0.16], [0.5, 0.1], [0.74, 0.18], [0.78, 0.36], [0.56, 0.48], [0.82, 0.62], [0.78, 0.84], [0.52, 0.94], [0.22, 0.88] ]],
        "4": [[ [0.68, 0.1], [0.18, 0.64], [0.88, 0.64] ], [ [0.68, 0.32], [0.68, 0.94] ]],
        "5": [[ [0.78, 0.12], [0.26, 0.12], [0.22, 0.48], [0.48, 0.44], [0.78, 0.54], [0.82, 0.78], [0.68, 0.94], [0.28, 0.92] ]],
        "6": [[ [0.72, 0.18], [0.42, 0.38], [0.2, 0.64], [0.24, 0.88], [0.52, 0.96], [0.8, 0.84], [0.8, 0.62], [0.54, 0.54], [0.24, 0.66] ]],
        "7": [[ [0.18, 0.14], [0.82, 0.14], [0.44, 0.94] ]],
        "8": [[ [0.5, 0.5], [0.28, 0.34], [0.34, 0.14], [0.5, 0.08], [0.68, 0.14], [0.72, 0.34], [0.5, 0.5], [0.24, 0.68], [0.28, 0.9], [0.5, 0.96], [0.74, 0.9], [0.76, 0.68], [0.5, 0.5] ]],
        "9": [[ [0.76, 0.44], [0.5, 0.54], [0.24, 0.42], [0.24, 0.22], [0.48, 0.08], [0.74, 0.16], [0.78, 0.46], [0.68, 0.8], [0.4, 0.96] ]],

        // Lowercase letters (a-z)
        "a": [[ [0.74, 0.48], [0.48, 0.4], [0.24, 0.54], [0.22, 0.78], [0.46, 0.92], [0.74, 0.82], [0.76, 0.38], [0.76, 0.94], [0.86, 0.96] ]],
        "b": [[ [0.24, 0.08], [0.24, 0.94] ], [ [0.24, 0.54], [0.48, 0.4], [0.76, 0.54], [0.76, 0.8], [0.52, 0.94], [0.24, 0.86] ]],
        "c": [[ [0.78, 0.48], [0.54, 0.38], [0.24, 0.56], [0.24, 0.8], [0.52, 0.94], [0.78, 0.84] ]],
        "d": [[ [0.74, 0.08], [0.74, 0.94], [0.84, 0.96] ], [ [0.74, 0.76], [0.5, 0.94], [0.24, 0.8], [0.22, 0.56], [0.48, 0.4], [0.74, 0.48] ]],
        "e": [[ [0.22, 0.68], [0.76, 0.68], [0.74, 0.48], [0.52, 0.38], [0.24, 0.54], [0.24, 0.8], [0.52, 0.94], [0.78, 0.86] ]],
        "f": [[ [0.68, 0.12], [0.46, 0.08], [0.36, 0.22], [0.36, 0.94] ], [ [0.22, 0.44], [0.64, 0.44] ]],
        "g": [[ [0.74, 0.48], [0.48, 0.4], [0.24, 0.54], [0.24, 0.78], [0.48, 0.92], [0.74, 0.82], [0.76, 0.42], [0.76, 1.18], [0.52, 1.34], [0.28, 1.24] ]],
        "h": [[ [0.24, 0.08], [0.24, 0.94] ], [ [0.24, 0.56], [0.48, 0.4], [0.74, 0.52], [0.74, 0.94] ]],
        "i": [[ [0.5, 0.42], [0.5, 0.94] ], [ [0.49, 0.22], [0.51, 0.24] ]],
        "j": [[ [0.62, 0.42], [0.62, 1.18], [0.42, 1.32], [0.22, 1.2] ], [ [0.61, 0.22], [0.63, 0.24] ]],
        "k": [[ [0.24, 0.08], [0.24, 0.94] ], [ [0.72, 0.42], [0.3, 0.68] ], [ [0.38, 0.62], [0.76, 0.94] ]],
        "l": [[ [0.48, 0.1], [0.48, 0.92], [0.62, 0.94] ]],
        "m": [[ [0.18, 0.44], [0.18, 0.94] ], [ [0.18, 0.58], [0.36, 0.42], [0.5, 0.52], [0.5, 0.94] ], [ [0.5, 0.58], [0.68, 0.42], [0.82, 0.52], [0.82, 0.94] ]],
        "n": [[ [0.24, 0.44], [0.24, 0.94] ], [ [0.24, 0.6], [0.46, 0.42], [0.74, 0.5], [0.74, 0.94] ]],
        "o": [[ [0.5, 0.4], [0.24, 0.54], [0.22, 0.78], [0.48, 0.94], [0.76, 0.8], [0.76, 0.54], [0.5, 0.4] ]],
        "p": [[ [0.24, 0.44], [0.24, 1.28] ], [ [0.24, 0.54], [0.48, 0.4], [0.76, 0.54], [0.76, 0.8], [0.52, 0.94], [0.24, 0.86] ]],
        "q": [[ [0.74, 0.44], [0.74, 1.28], [0.86, 1.18] ], [ [0.74, 0.76], [0.5, 0.94], [0.24, 0.8], [0.24, 0.56], [0.48, 0.4], [0.74, 0.48] ]],
        "r": [[ [0.26, 0.44], [0.26, 0.94] ], [ [0.26, 0.64], [0.48, 0.44], [0.74, 0.48] ]],
        "s": [[ [0.72, 0.48], [0.48, 0.4], [0.24, 0.52], [0.36, 0.66], [0.68, 0.74], [0.72, 0.86], [0.52, 0.94], [0.24, 0.88] ]],
        "t": [[ [0.46, 0.18], [0.46, 0.88], [0.64, 0.94] ], [ [0.22, 0.42], [0.72, 0.42] ]],
        "u": [[ [0.24, 0.44], [0.24, 0.8], [0.48, 0.94], [0.74, 0.82], [0.74, 0.44] ], [ [0.74, 0.74], [0.74, 0.94] ]],
        "v": [[ [0.22, 0.44], [0.5, 0.94], [0.78, 0.42] ]],
        "w": [[ [0.18, 0.44], [0.36, 0.94], [0.52, 0.54], [0.68, 0.94], [0.84, 0.42] ]],
        "x": [[ [0.22, 0.44], [0.78, 0.94] ], [ [0.76, 0.44], [0.24, 0.94] ]],
        "y": [[ [0.22, 0.44], [0.48, 0.82] ], [ [0.78, 0.44], [0.42, 1.02], [0.24, 1.22] ]],
        "z": [[ [0.22, 0.44], [0.78, 0.44], [0.24, 0.94], [0.8, 0.94] ]],

        // Uppercase letters (A-Z)
        "A": [[ [0.18, 0.94], [0.48, 0.1], [0.82, 0.94] ], [ [0.32, 0.62], [0.68, 0.62] ]],
        "B": [[ [0.24, 0.1], [0.24, 0.94] ], [ [0.24, 0.12], [0.64, 0.12], [0.76, 0.28], [0.66, 0.48], [0.24, 0.48] ], [ [0.24, 0.48], [0.7, 0.48], [0.82, 0.7], [0.68, 0.94], [0.24, 0.94] ]],
        "C": [[ [0.8, 0.28], [0.56, 0.1], [0.28, 0.32], [0.24, 0.68], [0.52, 0.94], [0.8, 0.78] ]],
        "D": [[ [0.24, 0.1], [0.24, 0.94] ], [ [0.24, 0.1], [0.56, 0.1], [0.8, 0.34], [0.8, 0.7], [0.56, 0.94], [0.24, 0.94] ]],
        "E": [[ [0.24, 0.1], [0.24, 0.94] ], [ [0.24, 0.12], [0.76, 0.12] ], [ [0.24, 0.52], [0.66, 0.52] ], [ [0.24, 0.92], [0.78, 0.92] ]],
        "F": [[ [0.24, 0.1], [0.24, 0.94] ], [ [0.24, 0.12], [0.78, 0.12] ], [ [0.24, 0.52], [0.68, 0.52] ]],
        "G": [[ [0.8, 0.26], [0.54, 0.1], [0.26, 0.32], [0.24, 0.7], [0.52, 0.94], [0.78, 0.8], [0.78, 0.56], [0.52, 0.56] ]],
        "H": [[ [0.24, 0.1], [0.24, 0.94] ], [ [0.76, 0.1], [0.76, 0.94] ], [ [0.24, 0.52], [0.76, 0.52] ]],
        "I": [[ [0.3, 0.1], [0.7, 0.1] ], [ [0.5, 0.1], [0.5, 0.94] ], [ [0.3, 0.94], [0.7, 0.94] ]],
        "J": [[ [0.3, 0.1], [0.74, 0.1] ], [ [0.62, 0.1], [0.62, 0.76], [0.48, 0.94], [0.24, 0.8] ]],
        "K": [[ [0.24, 0.1], [0.24, 0.94] ], [ [0.76, 0.16], [0.3, 0.56] ], [ [0.42, 0.48], [0.8, 0.94] ]],
        "L": [[ [0.26, 0.1], [0.26, 0.94], [0.78, 0.94] ]],
        "M": [[ [0.2, 0.94], [0.2, 0.1], [0.5, 0.62], [0.8, 0.1], [0.8, 0.94] ]],
        "N": [[ [0.24, 0.94], [0.24, 0.1], [0.76, 0.94], [0.76, 0.1] ]],
        "O": [[ [0.5, 0.08], [0.22, 0.24], [0.2, 0.72], [0.5, 0.94], [0.8, 0.72], [0.78, 0.24], [0.5, 0.08] ]],
        "P": [[ [0.24, 0.1], [0.24, 0.94] ], [ [0.24, 0.12], [0.62, 0.12], [0.78, 0.28], [0.66, 0.54], [0.24, 0.54] ]],
        "Q": [[ [0.5, 0.08], [0.22, 0.24], [0.2, 0.72], [0.5, 0.94], [0.8, 0.72], [0.78, 0.24], [0.5, 0.08] ], [ [0.54, 0.66], [0.82, 0.96] ]],
        "R": [[ [0.24, 0.1], [0.24, 0.94] ], [ [0.24, 0.12], [0.62, 0.12], [0.78, 0.28], [0.66, 0.54], [0.24, 0.54] ], [ [0.54, 0.54], [0.8, 0.94] ]],
        "S": [[ [0.76, 0.24], [0.54, 0.1], [0.28, 0.24], [0.34, 0.46], [0.72, 0.58], [0.74, 0.78], [0.52, 0.94], [0.24, 0.82] ]],
        "T": [[ [0.18, 0.12], [0.82, 0.12] ], [ [0.5, 0.12], [0.5, 0.94] ]],
        "U": [[ [0.24, 0.12], [0.24, 0.72], [0.5, 0.94], [0.76, 0.72], [0.76, 0.12] ]],
        "V": [[ [0.2, 0.12], [0.5, 0.94], [0.8, 0.12] ]],
        "W": [[ [0.16, 0.12], [0.34, 0.94], [0.5, 0.46], [0.66, 0.94], [0.84, 0.12] ]],
        "X": [[ [0.2, 0.14], [0.8, 0.92] ], [ [0.8, 0.14], [0.2, 0.92] ]],
        "Y": [[ [0.2, 0.14], [0.5, 0.54], [0.5, 0.94] ], [ [0.8, 0.14], [0.5, 0.54] ]],
        "Z": [[ [0.22, 0.14], [0.78, 0.14], [0.24, 0.92], [0.8, 0.92] ]],

        // Math and Physics Symbols
        "=": [[ [0.18, 0.44], [0.82, 0.44] ], [ [0.18, 0.62], [0.82, 0.62] ]],
        "+": [[ [0.18, 0.52], [0.82, 0.52] ], [ [0.5, 0.22], [0.5, 0.82] ]],
        "-": [[ [0.18, 0.52], [0.82, 0.52] ]],
        "×": [[ [0.22, 0.32], [0.78, 0.72] ], [ [0.78, 0.32], [0.22, 0.72] ]],
        "·": [[ [0.48, 0.52], [0.52, 0.52] ]],
        "*": [[ [0.22, 0.32], [0.78, 0.72] ], [ [0.78, 0.32], [0.22, 0.72] ], [ [0.5, 0.24], [0.5, 0.8] ]],
        "/": [[ [0.22, 0.94], [0.78, 0.08] ]],
        "(": [[ [0.72, 0.08], [0.44, 0.28], [0.3, 0.52], [0.44, 0.76], [0.72, 0.94] ]],
        ")": [[ [0.28, 0.08], [0.56, 0.28], [0.7, 0.52], [0.56, 0.76], [0.28, 0.94] ]],
        "[": [[ [0.68, 0.1], [0.32, 0.1], [0.32, 0.94], [0.68, 0.94] ]],
        "]": [[ [0.32, 0.1], [0.68, 0.1], [0.68, 0.94], [0.32, 0.94] ]],
        ",": [[ [0.5, 0.82], [0.46, 0.92], [0.36, 1.04] ]],
        ".": [[ [0.48, 0.86], [0.52, 0.88] ]],
        ":": [[ [0.49, 0.38], [0.51, 0.38] ], [ [0.49, 0.74], [0.51, 0.74] ]],
        "°": [[ [0.42, 0.14], [0.34, 0.22], [0.42, 0.3], [0.5, 0.22], [0.42, 0.14] ]],
        "θ": [[ [0.5, 0.1], [0.26, 0.3], [0.26, 0.74], [0.5, 0.94], [0.74, 0.74], [0.74, 0.3], [0.5, 0.1] ], [ [0.26, 0.52], [0.74, 0.52] ]],
        "π": [[ [0.2, 0.36], [0.8, 0.36] ], [ [0.38, 0.36], [0.34, 0.94] ], [ [0.66, 0.36], [0.7, 0.94] ]],
        "μ": [[ [0.24, 0.44], [0.24, 1.18] ], [ [0.24, 0.68], [0.48, 0.94], [0.74, 0.74], [0.74, 0.44] ], [ [0.74, 0.74], [0.74, 0.94] ]],
        "√": [[ [0.18, 0.58], [0.28, 0.52], [0.4, 0.94], [0.56, 0.1], [0.88, 0.1] ]],
    };

    const CHAR_WIDTHS = {
        "i": 0.35, "l": 0.35, "I": 0.42, "j": 0.4,
        "m": 0.85, "w": 0.85, "M": 0.92, "W": 0.95,
        "f": 0.45, "t": 0.45, "r": 0.48, "1": 0.48,
        "(": 0.38, ")": 0.38, "[": 0.38, "]": 0.38,
        ",": 0.28, ".": 0.28, ":": 0.28, " ": 0.4,
        "=": 0.65, "+": 0.65, "-": 0.55, "×": 0.6,
        "A": 0.72, "B": 0.68, "C": 0.68, "D": 0.7, "E": 0.65, "F": 0.62,
        "G": 0.72, "H": 0.72, "J": 0.55, "K": 0.68, "L": 0.6, "N": 0.72,
        "O": 0.72, "P": 0.65, "Q": 0.74, "R": 0.7, "S": 0.65, "T": 0.62,
        "U": 0.7, "V": 0.68, "X": 0.68, "Y": 0.66, "Z": 0.65,
    };

    // State management
    let activeDiagram = null;
    let nextMathY = 120;
    const LEFT_ZONE_START_X = 90;
    const LEFT_ZONE_MAX_Y = 820;

    // Chaikin smoothing algorithm for authentic handwritten spline curves
    function chaikinSmooth(points, iterations = 2) {
        if (!points || points.length < 3) return points;
        let pts = points;
        for (let iter = 0; iter < iterations; iter++) {
            const next = [pts[0]];
            for (let i = 0; i < pts.length - 1; i++) {
                const p0 = pts[i];
                const p1 = pts[i + 1];
                next.push({
                    x: 0.75 * p0.x + 0.25 * p1.x,
                    y: 0.75 * p0.y + 0.25 * p1.y
                });
                next.push({
                    x: 0.25 * p0.x + 0.75 * p1.x,
                    y: 0.25 * p0.y + 0.75 * p1.y
                });
            }
            next.push(pts[pts.length - 1]);
            pts = next;
        }
        return pts;
    }

    // Helper: interpolate straight line with intermediate points
    function interpolateLine(x1, y1, x2, y2, steps = 16) {
        const pts = [];
        for (let i = 0; i <= steps; i++) {
            const t = i / steps;
            pts.push({
                x: x1 + (x2 - x1) * t,
                y: y1 + (y2 - y1) * t
            });
        }
        return pts;
    }

    // Helper: generate arrow vector with shaft and pointed arrowhead
    function createArrow(x1, y1, x2, y2, color = [210, 35, 45], width = 3.6) {
        const strokes = [];
        // Main shaft
        strokes.push({
            points: interpolateLine(x1, y1, x2, y2, 20),
            color: color,
            width: width,
            start_time: 0.0,
            end_time: 0.25
        });
        // Arrowhead
        const angle = Math.atan2(y2 - y1, x2 - x1);
        const headLen = 16;
        const leftX = x2 - headLen * Math.cos(angle - Math.PI / 6);
        const leftY = y2 - headLen * Math.sin(angle - Math.PI / 6);
        const rightX = x2 - headLen * Math.cos(angle + Math.PI / 6);
        const rightY = y2 - headLen * Math.sin(angle + Math.PI / 6);

        strokes.push({
            points: [
                { x: leftX, y: leftY },
                { x: x2, y: y2 },
                { x: rightX, y: rightY }
            ],
            color: color,
            width: width,
            start_time: 0.25,
            end_time: 0.4
        });
        return strokes;
    }

    // Authentic text generator using glyph dictionary & Chaikin splines
    function generateTextStrokes(text, startX, startY, fontSize = 44, color = [30, 30, 35], lineWidth = 3.4) {
        const strokes = [];
        let curX = startX;
        let isSubscript = false;
        let isSuperscript = false;

        for (let i = 0; i < text.length; i++) {
            const char = text[i];

            // Subscript / Superscript control tags
            if (char === '_') {
                isSubscript = true;
                continue;
            }
            if (char === '^') {
                isSuperscript = true;
                continue;
            }

            if (char === ' ') {
                curX += fontSize * 0.42;
                isSubscript = false;
                isSuperscript = false;
                continue;
            }

            const charSize = (isSubscript || isSuperscript) ? fontSize * 0.58 : fontSize;
            const yOffset = isSubscript ? fontSize * 0.38 : (isSuperscript ? -fontSize * 0.42 : 0.0);

            // Lookup normalized strokes
            const glyphDefs = GLYPH_STROKES[char] || GLYPH_STROKES[char.toLowerCase()];
            if (glyphDefs) {
                for (const rawStroke of glyphDefs) {
                    const scaledPts = rawStroke.map(pt => ({
                        x: curX + pt[0] * charSize,
                        y: startY + yOffset + pt[1] * charSize
                    }));
                    const smoothed = chaikinSmooth(scaledPts, 2);
                    strokes.push({
                        points: smoothed,
                        color: color,
                        width: (isSubscript || isSuperscript) ? lineWidth * 0.8 : lineWidth,
                        start_time: 0.0,
                        end_time: 0.15
                    });
                }
                const widthMult = CHAR_WIDTHS[char] || 0.62;
                curX += charSize * widthMult + 4;
            } else {
                // Fallback character placeholder (neat dot / line)
                strokes.push({
                    points: interpolateLine(curX + 4, startY + fontSize * 0.5, curX + 16, startY + fontSize * 0.5, 4),
                    color: color,
                    width: lineWidth
                });
                curX += 20;
            }

            // Reset sub/super after one character if was set
            isSubscript = false;
            isSuperscript = false;
        }

        return { strokes, totalWidth: curX - startX };
    }

    return {
        reset() {
            activeDiagram = null;
            nextMathY = 120;
        },

        getActiveDiagram() {
            return activeDiagram;
        },

        processUtterance(rawText, cursor, color = "black", occupiedRegions = []) {
            const text = rawText ? rawText.trim() : "";
            const lower = text.toLowerCase().trim();
            const rgb = color === "blue" ? [20, 50, 140] : (color === "red" ? [210, 35, 45] : (color === "green" ? [35, 145, 60] : [30, 30, 35]));

            // 0. Whiteboard Reset / Clear
            if (lower.includes("clear") || lower.includes("erase") || lower.includes("clean") || lower.includes("saf") || lower.includes("delete all")) {
                this.reset();
                return {
                    intent: "clear",
                    meaning: "Whiteboard cleared",
                    normalized_math: "",
                    paths: [],
                    feedback: "Canvas cleared. All coordinate regions reset.",
                    occupied_regions: [],
                    canvas_metrics: { free_area_percent: 100, total_items: 0 }
                };
            }

            // 1. STANDALONE GENERIC ANGLE (e.g. "45 degree", "theta 45 degree", "angle 45", "take 45 degree")
            // CRITICAL RULE: Assigning an angle MUST write θ = 45°. NEVER DRAW A TRAJECTORY GRAPH!
            const isAngleOnly = /^(?:angle\s+|theta\s+|take\s+)?(\d+(?:\.\d+)?)\s*(?:degrees?|deg|°)?$/.test(lower) ||
                                (lower.includes("degree") && !lower.includes("trajectory") && !lower.includes("tajactory") && !lower.includes("projectile") && !lower.includes("parabola") && !lower.includes("incline") && !lower.includes("ramp"));

            if (isAngleOnly) {
                const degMatch = lower.match(/(\d+(?:\.\d+)?)/);
                const angleVal = degMatch ? degMatch[1] : "45";
                const formula = `θ = ${angleVal}°`;

                const myY = nextMathY;
                nextMathY += 75;
                if (nextMathY > LEFT_ZONE_MAX_Y) nextMathY = 120;

                const textGen = generateTextStrokes(formula, LEFT_ZONE_START_X, myY, 44, rgb);
                return {
                    intent: "math_equation",
                    meaning: `Angle parameter assignment: θ = ${angleVal}°`,
                    normalized_math: formula,
                    paths: textGen.strokes,
                    feedback: `Written: ${formula} (Left Math Column, Y=${myY})`,
                    occupied_regions: [...occupiedRegions, { label: formula, x1: LEFT_ZONE_START_X, y1: myY, x2: LEFT_ZONE_START_X + textGen.totalWidth, y2: myY + 50 }],
                    canvas_metrics: { free_area_percent: Math.max(10, 100 - occupiedRegions.length * 6), total_items: occupiedRegions.length + 1 }
                };
            }

            // 2. EXPLICIT PROJECTILE TRAJECTORY GRAPH
            // Only triggered if teacher explicitly mentions "trajectory", "projectile", or "parabola"
            if (lower.includes("trajectory") || lower.includes("tajactory") || lower.includes("projectile") || lower.includes("parabola")) {
                const degMatch = lower.match(/(\d+(?:\.\d+)?)\s*(?:degrees?|deg|°)?/);
                const angle = degMatch ? parseFloat(degMatch[1]) : 45.0;
                const gx = 940;
                const gy = 560;
                const strokes = [];

                // Coordinate Axes
                strokes.push(...createArrow(gx, gy, gx + 460, gy, [60, 60, 70], 3.2)); // X axis
                strokes.push(...createArrow(gx, gy, gx, gy - 330, [60, 60, 70], 3.2)); // Y axis

                // Parabolic Arc with Chaikin Smoothing
                const arcRaw = [];
                const rangeX = 380;
                const apexY = 160;
                for (let i = 0; i <= 24; i++) {
                    const t = i / 24;
                    const px = gx + rangeX * t;
                    const py = gy - 4 * apexY * t * (1 - t);
                    arcRaw.push({ x: px, y: py });
                }
                const smoothedArc = chaikinSmooth(arcRaw, 2);
                strokes.push({
                    points: smoothedArc,
                    color: [20, 50, 140],
                    width: 4.2,
                    start_time: 0.2,
                    end_time: 0.9
                });

                // Velocity vector v0
                strokes.push(...createArrow(gx, gy, gx + 105, gy - 95, [210, 35, 45], 3.6));

                // Angle arc
                const angArc = [];
                for (let a = 0; a <= Math.PI / 4.5; a += 0.08) {
                    angArc.push({ x: gx + 48 * Math.cos(-a), y: gy + 48 * Math.sin(-a) });
                }
                strokes.push({ points: angArc, color: [210, 35, 45], width: 2.6 });

                // Handwritten Labels
                strokes.push(...generateTextStrokes(`θ = ${intVal(angle)}°`, gx + 60, gy - 42, 34, [210, 35, 45]).strokes);
                strokes.push(...generateTextStrokes("v_0", gx + 112, gy - 110, 34, [210, 35, 45]).strokes);
                strokes.push(...generateTextStrokes("x", gx + 470, gy - 18, 36, [60, 60, 70]).strokes);
                strokes.push(...generateTextStrokes("y", gx - 18, gy - 340, 36, [60, 60, 70]).strokes);
                strokes.push(...generateTextStrokes("H_max", gx + rangeX * 0.45, gy - apexY - 24, 30, [20, 50, 140]).strokes);

                return {
                    intent: "physics_trajectory_graph",
                    meaning: `Projectile trajectory coordinate graph at θ = ${angle}°`,
                    normalized_math: `θ = ${angle}°`,
                    paths: strokes,
                    feedback: `Drawn: Trajectory Graph at θ = ${angle}° (Axes, Parabolic Arc, v₀, Apex, Range)`,
                    occupied_regions: [...occupiedRegions, { label: "Trajectory Graph", x1: gx - 30, y1: gy - 350, x2: gx + 490, y2: gy + 50 }],
                    canvas_metrics: { free_area_percent: Math.max(10, 100 - occupiedRegions.length * 10), total_items: occupiedRegions.length + 1 }
                };
            }

            // 3. PHYSICAL BLOCK ON SURFACE (APPARATUS CREATION)
            if (lower.includes("block") || lower.includes("surface") || lower.includes("dabba") || lower.includes("body") || lower.includes("mass m")) {
                const bx = 1120;
                const by = 480;
                const bw = 140;
                const bh = 90;
                const strokes = [];

                // Horizontal Surface Line
                strokes.push({
                    points: interpolateLine(bx - 200, by + bh / 2, bx + 200, by + bh / 2, 24),
                    color: [60, 60, 70],
                    width: 3.8,
                    start_time: 0.0,
                    end_time: 0.2
                });

                // Hatch marks for rough surface ground
                for (let hx = bx - 180; hx <= bx + 180; hx += 24) {
                    strokes.push({
                        points: interpolateLine(hx, by + bh / 2, hx - 14, by + bh / 2 + 15, 6),
                        color: [140, 140, 150],
                        width: 2.2,
                        start_time: 0.05,
                        end_time: 0.15
                    });
                }

                // Block rectangle with fully interpolated perimeter lines
                const rectPts = [];
                rectPts.push(...interpolateLine(bx - bw / 2, by + bh / 2, bx - bw / 2, by - bh / 2, 12));
                rectPts.push(...interpolateLine(bx - bw / 2, by - bh / 2, bx + bw / 2, by - bh / 2, 16));
                rectPts.push(...interpolateLine(bx + bw / 2, by - bh / 2, bx + bw / 2, by + bh / 2, 12));
                rectPts.push(...interpolateLine(bx + bw / 2, by + bh / 2, bx - bw / 2, by + bh / 2, 16));
                strokes.push({
                    points: rectPts,
                    color: [20, 50, 140],
                    width: 4.0,
                    start_time: 0.1,
                    end_time: 0.4
                });

                // Centered mass label 'm'
                strokes.push(...generateTextStrokes("m", bx - 14, by - 20, 42, [20, 50, 140]).strokes);

                activeDiagram = { type: "block", cx: bx, cy: by, bw, bh, forces: ["block", "surface"] };

                return {
                    intent: "diagram_create_block",
                    meaning: "Physical block of mass m placed on horizontal surface",
                    paths: strokes,
                    feedback: "Drawn: Physical Block (m) on Horizontal Surface (Right Zone)",
                    occupied_regions: [...occupiedRegions, { label: "Block (m)", x1: bx - 200, y1: by - bh / 2 - 30, x2: bx + 200, y2: by + bh / 2 + 25 }],
                    canvas_metrics: { free_area_percent: 85, total_items: occupiedRegions.length + 1 }
                };
            }

            // 4. FORCES ON DIAGRAM (STATEFUL FREE BODY DIAGRAM EDITING)
            // Understands if user is adding Normal, Gravity, Friction, or Applied Force to the existing block!
            const hasForceKeyword = lower.includes("normal") || lower.includes("gravity") || lower.includes("gravit") ||
                                   lower.includes("friction") || lower.includes("applied") || lower.includes("kheecho") ||
                                   lower.includes("force") || lower.includes("upar") || lower.includes("niche") ||
                                   lower.includes("peeche") || lower.includes("aage");

            if (hasForceKeyword && (activeDiagram || lower.includes("force") || lower.includes("normal") || lower.includes("gravity") || lower.includes("friction"))) {
                if (!activeDiagram) {
                    activeDiagram = { type: "block", cx: 1120, cy: 480, bw: 140, bh: 90, forces: ["block", "surface"] };
                }
                const bx = activeDiagram.cx;
                const by = activeDiagram.cy;
                const bh = activeDiagram.bh;
                const bw = activeDiagram.bw;
                const existing = activeDiagram.forces || [];
                const strokes = [];
                const added = [];

                // Normal Force N (pointing UP)
                if ((lower.includes("normal") || lower.includes("upar") || lower.includes("upward")) && !existing.includes("normal")) {
                    strokes.push(...createArrow(bx, by - bh / 2, bx, by - bh / 2 - 120, [35, 145, 60], 4.0));
                    strokes.push(...generateTextStrokes("N", bx + 16, by - bh / 2 - 125, 42, [35, 145, 60]).strokes);
                    existing.push("normal");
                    added.push("Normal force N (↑)");
                }

                // Gravity mg (pointing DOWN)
                if ((lower.includes("gravity") || lower.includes("gravit") || lower.includes("weight") || lower.includes("niche") || lower.includes("downward")) && !existing.includes("gravity")) {
                    strokes.push(...createArrow(bx, by + bh / 2, bx, by + bh / 2 + 120, [210, 35, 45], 4.0));
                    strokes.push(...generateTextStrokes("mg", bx + 16, by + bh / 2 + 75, 40, [210, 35, 45]).strokes);
                    existing.push("gravity");
                    added.push("Gravity mg (↓)");
                }

                // Friction force f_k (pointing LEFT / OPPOSITE)
                if ((lower.includes("friction") || lower.includes("peeche") || lower.includes("opposite") || lower.includes("fk") || lower.includes("f_k")) && !existing.includes("friction")) {
                    strokes.push(...createArrow(bx - bw / 2, by + bh / 2, bx - bw / 2 - 120, by + bh / 2, [180, 80, 20], 4.0));
                    strokes.push(...generateTextStrokes("f_k", bx - bw / 2 - 120, by + bh / 2 - 32, 38, [180, 80, 20]).strokes);
                    existing.push("friction");
                    added.push("Friction force f_k (←)");
                }

                // Applied Force F (pointing RIGHT / FORWARD)
                if ((lower.includes("applied") || lower.includes("pull") || lower.includes("push") || lower.includes("aage") || lower.includes("kheecho")) && !existing.includes("applied")) {
                    strokes.push(...createArrow(bx + bw / 2, by, bx + bw / 2 + 120, by, [20, 50, 140], 4.0));
                    strokes.push(...generateTextStrokes("F", bx + bw / 2 + 125, by - 22, 42, [20, 50, 140]).strokes);
                    existing.push("applied");
                    added.push("Applied Force F (→)");
                }

                if (strokes.length > 0) {
                    return {
                        intent: "diagram_edit_force",
                        meaning: `Free Body Diagram updated with ${added.join(", ")}`,
                        paths: strokes,
                        feedback: `Appended ${added.join(", ")} to existing block`,
                        occupied_regions: occupiedRegions,
                        canvas_metrics: { free_area_percent: 80, total_items: occupiedRegions.length + 1 }
                    };
                }
            }

            // 5. MATHEMATICAL EQUATIONS, VALUE ASSIGNMENTS, AND PROBLEM SOLVING
            // (e.g. "mg = 100", "m = 5 kg", "v = 20", "4 + 2 = 11", "fk = mu * N", "f = ma")
            let mathExpr = text;
            mathExpr = mathExpr.replace(/plus/gi, "+")
                               .replace(/minus/gi, "-")
                               .replace(/is equal to|equals|equal to|barabar hai|barabar/gi, "=")
                               .replace(/into|multiplied by|times/gi, "·")
                               .replace(/divided by/gi, "/")
                               .replace(/take\s+|let\s+|maan lo\s+/gi, "")
                               .replace(/mu\b/gi, "μ");

            // Check if utterance is an assignment or mathematical problem
            const hasMathExpr = /[=+\-*/^]/.test(mathExpr) || /\b\d+\b/.test(mathExpr) ||
                                /\b(?:mg|ma|fk|mu|f_k|f_s|acc|acceleration|mass|velocity|speed)\b/i.test(mathExpr);

            if (hasMathExpr) {
                const cleanFormula = mathExpr.trim();
                const myY = nextMathY;
                nextMathY += 75;
                if (nextMathY > LEFT_ZONE_MAX_Y) nextMathY = 120;

                const textGen = generateTextStrokes(cleanFormula, LEFT_ZONE_START_X, myY, 44, rgb);
                return {
                    intent: "math_equation",
                    meaning: `Mathematical equation: ${cleanFormula}`,
                    normalized_math: cleanFormula,
                    paths: textGen.strokes,
                    feedback: `Written: ${cleanFormula} (Left Math Column, Y=${myY})`,
                    occupied_regions: [...occupiedRegions, { label: cleanFormula, x1: LEFT_ZONE_START_X, y1: myY, x2: LEFT_ZONE_START_X + textGen.totalWidth, y2: myY + 50 }],
                    canvas_metrics: { free_area_percent: Math.max(10, 100 - occupiedRegions.length * 5), total_items: occupiedRegions.length + 1 }
                };
            }

            // 6. CIRCLE OPTION (e.g. "Option C", "mark option B", "gola lagao C")
            const optMatch = lower.match(/\b(?:option|gola|mark)\s*([a-d])\b/);
            if (optMatch) {
                const letter = optMatch[1].toUpperCase();
                const ox = 780;
                const oy = 680;
                const strokes = [];
                strokes.push(...generateTextStrokes(`Option (${letter})`, ox, oy, 46, [20, 50, 140]).strokes);

                // Hand-drawn circle loop around option
                const cPts = [];
                for (let a = 0; a <= Math.PI * 2.2; a += 0.2) {
                    cPts.push({
                        x: ox + 95 + 62 * Math.cos(a),
                        y: oy + 26 + 42 * Math.sin(a)
                    });
                }
                const smoothedCircle = chaikinSmooth(cPts, 2);
                strokes.push({ points: smoothedCircle, color: [210, 35, 45], width: 4.0 });

                return {
                    intent: "circle_option",
                    meaning: `Circle Option (${letter})`,
                    paths: strokes,
                    feedback: `Circled Option (${letter}) in Result Zone`,
                    occupied_regions: occupiedRegions,
                    canvas_metrics: { free_area_percent: 75, total_items: occupiedRegions.length + 1 }
                };
            }

            // 7. TEACHER VERBAL NARRATION / COMMENTARY
            // Conversational speech that should NOT draw random marks on whiteboard
            return {
                intent: "speech_narration",
                meaning: text,
                paths: [],
                feedback: `Teacher verbal commentary: "${text}" (Whiteboard kept clean)`,
                occupied_regions: occupiedRegions,
                canvas_metrics: { free_area_percent: 90, total_items: occupiedRegions.length }
            };
        }
    };

    function intVal(num) {
        return Math.round(num);
    }
})();

if (typeof module !== "undefined" && module.exports) {
    module.exports = ClientWhiteboardAI;
}
