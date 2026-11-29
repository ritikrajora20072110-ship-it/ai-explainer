import math
from typing import List, Tuple, Dict, Any, Optional
from app.models.schemas import StrokePath, StrokePoint
from app.visual.glyphic_handwriting import GlyphicHandwritingEngine

class GenerativePhysicsDiagrams:
    """
    Synthesizes scientific diagrams and function graphs without text paragraphs:
    - Trajectory Graph at arbitrary angle (e.g. 4°, 30°, 45°) with coordinate axes & formulas
    - Concept Ball sitting on ground with physics properties
    - Inclined plane with free-body forces (mg, N, theta)
    - Spring-mass oscillator system
    - Free-body diagram (FBD)
    - Simple pendulum
    - Wave / Harmonic oscillations (sin x with A, lambda)
    - Geometric circle with radius
    """

    @classmethod
    def generate_ball(
        cls,
        cx: float,
        cy: float,
        radius: float = 38.0,
        color: Tuple[int, int, int] = (20, 50, 140),
        accent_color: Tuple[int, int, int] = (210, 35, 45),
        line_width: float = 3.5,
        draw_ground: bool = True,
        start_time: float = 0.0,
        end_time: float = 1.8,
    ) -> List[StrokePath]:
        """
        Draws a pure visual concept sketch of a ball:
        - Ball circle perimeter
        - Center-of-mass dot
        - Radius dimension line and 'r' label
        - Mass label 'm'
        - Ground surface with diagonal hatch marks
        """
        paths: List[StrokePath] = []
        tot = end_time - start_time
        
        # 1. Circle body
        circle_pts: List[StrokePoint] = []
        n_pts = 40
        for i in range(n_pts + 1):
            t = i / float(n_pts)
            ang = t * (2.0 * math.pi + 0.08)
            circle_pts.append(StrokePoint(
                x=cx + radius * math.cos(ang),
                y=cy + radius * math.sin(ang),
                progress=t
            ))
        paths.append(StrokePath(
            points=circle_pts,
            color=color,
            width=line_width,
            start_time=start_time,
            end_time=start_time + tot * 0.45
        ))

        # 2. Center of mass dot
        dot = [
            StrokePoint(x=cx - 2.5, y=cy - 2.5, progress=0.0),
            StrokePoint(x=cx + 2.5, y=cy + 2.5, progress=1.0),
        ]
        paths.append(StrokePath(
            points=dot,
            color=accent_color,
            width=5.5,
            start_time=start_time + tot * 0.45,
            end_time=start_time + tot * 0.55
        ))

        # 3. Radius arrow & 'r'
        r_pts = [
            StrokePoint(x=cx, y=cy, progress=0.0),
            StrokePoint(x=cx + radius * 0.707, y=cy - radius * 0.707, progress=1.0),
        ]
        paths.append(StrokePath(
            points=r_pts,
            color=(100, 105, 120),
            width=2.0,
            start_time=start_time + tot * 0.55,
            end_time=start_time + tot * 0.65
        ))
        paths.extend(
            GlyphicHandwritingEngine.generate_text_strokes(
                text="r",
                start_pos=(cx + radius * 0.35, cy - radius * 0.45),
                font_size=20.0,
                color=(100, 105, 120),
                start_time=start_time + tot * 0.65,
                end_time=start_time + tot * 0.75,
            )
        )

        # 4. Mass label 'm'
        paths.extend(
            GlyphicHandwritingEngine.generate_text_strokes(
                text="m",
                start_pos=(cx - 8.0, cy + 12.0),
                font_size=22.0,
                color=color,
                start_time=start_time + tot * 0.75,
                end_time=start_time + tot * 0.85,
            )
        )

        # 5. Ground surface line with hatch marks
        if draw_ground:
            ground_y = cy + radius + 4.0
            g_line = [
                StrokePoint(x=cx - radius * 2.2, y=ground_y, progress=0.0),
                StrokePoint(x=cx + radius * 2.2, y=ground_y, progress=1.0),
            ]
            paths.append(StrokePath(
                points=g_line,
                color=(70, 75, 85),
                width=2.8,
                start_time=start_time + tot * 0.85,
                end_time=start_time + tot * 0.95
            ))

            # Ground diagonal hatches
            h_len = 10.0
            for hx in range(int(cx - radius * 2.0), int(cx + radius * 2.0), 16):
                paths.append(StrokePath(
                    points=[
                        StrokePoint(x=hx, y=ground_y, progress=0.0),
                        StrokePoint(x=hx - h_len, y=ground_y + h_len, progress=1.0)
                    ],
                    color=(160, 165, 175),
                    width=1.5,
                    start_time=start_time + tot * 0.95,
                    end_time=end_time
                ))

        return paths

    @classmethod
    def generate_trajectory_graph(
        cls,
        origin_x: float,
        origin_y: float,
        angle_deg: float = 4.0,
        graph_width: float = 560.0,
        graph_height: float = 260.0,
        color: Tuple[int, int, int] = (20, 50, 140),
        accent_color: Tuple[int, int, int] = (210, 35, 45),
        curve_color: Tuple[int, int, int] = (30, 144, 255),
    ) -> List[StrokePath]:
        """
        Draws a scientific Trajectory Graph showing:
        - X-axis (Distance x) and Y-axis (Height y) with coordinate arrows & tick marks
        - Origin O(0,0) with launch ball
        - Launch velocity vector v0 at specified angle (e.g. 4°, 30°, 45°)
        - Angle arc with theta label (e.g. θ = 4°)
        - Calculated parabolic trajectory curve y(x) = x*tan(theta) - (g*x^2)/(2*v0^2*cos^2(theta))
        - Peak vertex H_max with dashed drop line and formula
        - Landing point Range R with formula
        - Educational trajectory equation badge
        """
        paths: List[StrokePath] = []
        angle_clean = max(1.0, min(88.0, float(angle_deg)))

        # -------------------------------------------------------------
        # 0. Formula Header / Trajectory Equation Badge
        # -------------------------------------------------------------
        eq_y = origin_y - graph_height - 65.0
        paths.extend(
            GlyphicHandwritingEngine.generate_text_strokes(
                text=f"Trajectory: y = x·tan({int(angle_clean)}°) - (g·x²)/(2·v₀²·cos²{int(angle_clean)}°)",
                start_pos=(origin_x, eq_y),
                font_size=24.0,
                color=(20, 40, 100),
                start_time=0.0,
                end_time=0.4,
            )
        )

        # -------------------------------------------------------------
        # 1. Coordinate Axes & Arrows
        # -------------------------------------------------------------
        # Y axis (Height)
        paths.extend(
            GlyphicHandwritingEngine.generate_arrow(
                x1=origin_x,
                y1=origin_y,
                x2=origin_x,
                y2=origin_y - graph_height - 35.0,
                color=(60, 65, 75),
                line_width=2.6,
                start_time=0.4,
                end_time=0.75,
            )
        )
        paths.extend(
            GlyphicHandwritingEngine.generate_text_strokes(
                text="y (Height)",
                start_pos=(origin_x - 30.0, origin_y - graph_height - 45.0),
                font_size=22.0,
                color=(60, 65, 75),
                start_time=0.75,
                end_time=0.95,
            )
        )

        # X axis (Distance / Range)
        paths.extend(
            GlyphicHandwritingEngine.generate_arrow(
                x1=origin_x,
                y1=origin_y,
                x2=origin_x + graph_width + 45.0,
                y2=origin_y,
                color=(60, 65, 75),
                line_width=2.6,
                start_time=0.95,
                end_time=1.3,
            )
        )
        paths.extend(
            GlyphicHandwritingEngine.generate_text_strokes(
                text="x (Distance)",
                start_pos=(origin_x + graph_width + 10.0, origin_y + 30.0),
                font_size=22.0,
                color=(60, 65, 75),
                start_time=1.3,
                end_time=1.5,
            )
        )

        # Origin 'O'
        paths.extend(
            GlyphicHandwritingEngine.generate_text_strokes(
                text="O",
                start_pos=(origin_x - 22.0, origin_y + 24.0),
                font_size=20.0,
                color=(90, 95, 105),
                start_time=1.5,
                end_time=1.65,
            )
        )

        # -------------------------------------------------------------
        # 2. Launch Ball at Origin
        # -------------------------------------------------------------
        ball_r = 10.0
        ball_pts = []
        for i in range(25):
            t = i / 24.0
            ang = t * (2.0 * math.pi + 0.1)
            ball_pts.append(StrokePoint(
                x=origin_x + ball_r * math.cos(ang),
                y=origin_y - ball_r + ball_r * math.sin(ang),
                progress=t
            ))
        paths.append(StrokePath(
            points=ball_pts,
            color=color,
            width=2.8,
            start_time=1.65,
            end_time=1.85
        ))

        # -------------------------------------------------------------
        # 3. Launch Velocity Vector v0 & Angle Arc
        # -------------------------------------------------------------
        arrow_len = 110.0
        # For visual clarity: if angle is shallow (like 4°), give the launch arrow a subtle visual
        # elevation minimum of 10° so it does not collapse into the horizontal axis line,
        # while explicitly annotating "θ = 4°"!
        vis_angle = max(angle_clean, 10.0) if angle_clean < 12.0 else angle_clean
        vis_rad = math.radians(vis_angle)

        v_end_x = origin_x + arrow_len * math.cos(vis_rad)
        v_end_y = origin_y - ball_r - arrow_len * math.sin(vis_rad)
        paths.extend(
            GlyphicHandwritingEngine.generate_arrow(
                x1=origin_x,
                y1=origin_y - ball_r,
                x2=v_end_x,
                y2=v_end_y,
                color=accent_color,
                line_width=3.2,
                start_time=1.85,
                end_time=2.15,
            )
        )
        paths.extend(
            GlyphicHandwritingEngine.generate_text_strokes(
                text="v₀",
                start_pos=(v_end_x + 8.0, v_end_y - 6.0),
                font_size=26.0,
                color=accent_color,
                start_time=2.15,
                end_time=2.3,
            )
        )

        # Angle Arc
        arc_r = 55.0
        arc_pts = []
        for i in range(18):
            t = i / 17.0
            ang = -t * vis_rad
            arc_pts.append(StrokePoint(
                x=origin_x + arc_r * math.cos(ang),
                y=origin_y - ball_r + arc_r * math.sin(ang),
                progress=t
            ))
        paths.append(StrokePath(
            points=arc_pts,
            color=(80, 85, 95),
            width=2.0,
            start_time=2.3,
            end_time=2.45
        ))
        paths.extend(
            GlyphicHandwritingEngine.generate_text_strokes(
                text=f"θ={int(angle_clean)}°",
                start_pos=(origin_x + 65.0, origin_y - ball_r - 8.0),
                font_size=22.0,
                color=(80, 85, 95),
                start_time=2.45,
                end_time=2.65,
            )
        )

        # -------------------------------------------------------------
        # 4. Parabolic Trajectory Curve y(x)
        # -------------------------------------------------------------
        range_px = graph_width * 0.86
        # Shallow trajectory height scaling: for 4°, height is ~36px so curvature is clear
        if angle_clean <= 8.0:
            height_px = max(32.0, graph_height * 0.26 * (angle_clean / 8.0))
        elif angle_clean <= 25.0:
            height_px = graph_height * (0.26 + 0.35 * ((angle_clean - 8.0) / 17.0))
        else:
            height_px = min(graph_height * 0.85, graph_height * (0.61 + 0.24 * ((angle_clean - 25.0) / 35.0)))

        traj_pts = []
        n_steps = 60
        for i in range(n_steps + 1):
            u = i / float(n_steps) # 0 to 1
            cur_x = origin_x + u * range_px
            # Parabolic equation: 4 * H * u * (1 - u)
            cur_y = (origin_y - ball_r) - (4.0 * height_px * u * (1.0 - u))
            traj_pts.append(StrokePoint(x=cur_x, y=cur_y, progress=u))

        paths.append(StrokePath(
            points=traj_pts,
            color=curve_color,
            width=3.6,
            start_time=2.65,
            end_time=3.35,
        ))

        # -------------------------------------------------------------
        # 5. Apex Vertex H_max with dashed indicator
        # -------------------------------------------------------------
        apex_x = origin_x + range_px * 0.5
        apex_y = (origin_y - ball_r) - height_px

        # Dashed line from apex to x-axis
        h_dash_pts = [
            StrokePoint(x=apex_x, y=origin_y, progress=0.0),
            StrokePoint(x=apex_x, y=apex_y, progress=1.0),
        ]
        paths.append(StrokePath(
            points=h_dash_pts,
            color=(140, 145, 160),
            width=2.0,
            start_time=3.35,
            end_time=3.5,
        ))
        # Apex dot
        apex_dot = [
            StrokePoint(x=apex_x - 2, y=apex_y - 2, progress=0.0),
            StrokePoint(x=apex_x + 2, y=apex_y + 2, progress=1.0),
        ]
        paths.append(StrokePath(
            points=apex_dot,
            color=accent_color,
            width=5.0,
            start_time=3.5,
            end_time=3.6,
        ))

        # Peak height formula label: H = v0^2 sin^2(theta) / (2g)
        paths.extend(
            GlyphicHandwritingEngine.generate_text_strokes(
                text=f"H = v₀²·sin²({int(angle_clean)}°)/(2g)",
                start_pos=(apex_x - 70.0, apex_y - 18.0),
                font_size=20.0,
                color=(120, 125, 140),
                start_time=3.6,
                end_time=3.85,
            )
        )

        # -------------------------------------------------------------
        # 6. Landing Range R Point & Formula
        # -------------------------------------------------------------
        land_x = origin_x + range_px
        land_pts = []
        for i in range(25):
            t = i / 24.0
            ang = t * (2.0 * math.pi + 0.1)
            land_pts.append(StrokePoint(
                x=land_x + ball_r * math.cos(ang),
                y=origin_y - ball_r + ball_r * math.sin(ang),
                progress=t
            ))
        paths.append(StrokePath(
            points=land_pts,
            color=color,
            width=2.8,
            start_time=3.85,
            end_time=4.05,
        ))

        # Range tick on x-axis
        r_tick = [
            StrokePoint(x=land_x, y=origin_y - 8.0, progress=0.0),
            StrokePoint(x=land_x, y=origin_y + 8.0, progress=1.0),
        ]
        paths.append(StrokePath(
            points=r_tick,
            color=(70, 75, 85),
            width=2.2,
            start_time=4.05,
            end_time=4.15,
        ))

        # Range Formula: R = v0^2 sin(2*theta) / g
        double_angle = int(2 * angle_clean)
        paths.extend(
            GlyphicHandwritingEngine.generate_text_strokes(
                text=f"R = v₀²·sin({double_angle}°)/g",
                start_pos=(land_x - 90.0, origin_y + 26.0),
                font_size=21.0,
                color=(40, 45, 60),
                start_time=4.15,
                end_time=4.4,
            )
        )

        return paths

    @classmethod
    def generate_projectile_trajectory(
        cls,
        launch_x: float,
        launch_y: float,
        angle_deg: float = 45.0,
        range_dist: float = 480.0,
        height: float = 160.0,
        velocity_label: str = "v₀",
        color: Tuple[int, int, int] = (20, 50, 140),
        accent_color: Tuple[int, int, int] = (210, 35, 45),
        line_width: float = 3.5,
    ) -> List[StrokePath]:
        """Convenience method delegating to the full trajectory graph for consistent coordinate plotting."""
        return cls.generate_trajectory_graph(
            origin_x=launch_x,
            origin_y=launch_y,
            angle_deg=angle_deg,
            graph_width=range_dist,
            graph_height=height,
            color=color,
            accent_color=accent_color,
        )

    @classmethod
    def generate_sin_wave_graph(
        cls,
        origin_x: float,
        origin_y: float,
        width: float = 480.0,
        height: float = 120.0,
        cycles: float = 2.0,
        color: Tuple[int, int, int] = (30, 144, 255),
    ) -> List[StrokePath]:
        """Plots a sinusoidal oscillation/wave with coordinate axes."""
        paths: List[StrokePath] = []
        
        # Center axis (X)
        axis = [
            StrokePoint(x=origin_x, y=origin_y, progress=0.0),
            StrokePoint(x=origin_x + width + 30.0, y=origin_y, progress=1.0),
        ]
        paths.append(StrokePath(points=axis, color=(90, 95, 105), width=2.0, start_time=0.0, end_time=0.3))

        # Y axis
        y_axis = [
            StrokePoint(x=origin_x, y=origin_y + height + 20.0, progress=0.0),
            StrokePoint(x=origin_x, y=origin_y - height - 20.0, progress=1.0),
        ]
        paths.append(StrokePath(points=y_axis, color=(90, 95, 105), width=2.0, start_time=0.3, end_time=0.6))

        # Sine wave
        wave_pts = []
        n_pts = 60
        for i in range(n_pts + 1):
            t = i / float(n_pts)
            px = origin_x + t * width
            py = origin_y - height * math.sin(t * cycles * 2.0 * math.pi)
            wave_pts.append(StrokePoint(x=px, y=py, progress=t))
        paths.append(StrokePath(points=wave_pts, color=color, width=3.2, start_time=0.6, end_time=1.5))

        # Amplitude label A and wavelength label lambda
        paths.extend(
            GlyphicHandwritingEngine.generate_text_strokes(
                text="A",
                start_pos=(origin_x - 22.0, origin_y - height + 10.0),
                font_size=24.0,
                color=(120, 120, 135),
                start_time=1.5,
                end_time=1.7,
            )
        )
        paths.extend(
            GlyphicHandwritingEngine.generate_text_strokes(
                text="λ",
                start_pos=(origin_x + width / cycles - 20.0, origin_y + 24.0),
                font_size=26.0,
                color=(120, 120, 135),
                start_time=1.7,
                end_time=1.9,
            )
        )

        return paths

    @classmethod
    def generate_inclined_plane(
        cls,
        origin_x: float,
        origin_y: float,
        angle_deg: float = 30.0,
        length: float = 320.0,
        mass_label: str = "m",
        color: Tuple[int, int, int] = (20, 50, 140),
        accent_color: Tuple[int, int, int] = (210, 35, 45),
        start_time: float = 0.0,
        end_time: float = 2.5,
    ) -> List[StrokePath]:
        """Draws an inclined plane ramp with a mass block and free-body forces."""
        paths: List[StrokePath] = []
        tot_time = end_time - start_time
        rad = math.radians(angle_deg)

        base_w = length * math.cos(rad)
        height = length * math.sin(rad)

        p1 = (origin_x, origin_y)
        p2 = (origin_x + base_w, origin_y)
        p3 = (origin_x + base_w, origin_y - height)

        t_ramp = start_time + tot_time * 0.35
        ramp_pts = [
            StrokePoint(x=p1[0], y=p1[1], progress=0.0),
            StrokePoint(x=p2[0], y=p2[1], progress=0.33),
            StrokePoint(x=p3[0], y=p3[1], progress=0.66),
            StrokePoint(x=p1[0], y=p1[1], progress=1.0),
        ]
        paths.append(StrokePath(points=ramp_pts, color=(50, 55, 65), width=3.0, start_time=start_time, end_time=t_ramp))

        paths.extend(
            GlyphicHandwritingEngine.generate_text_strokes(
                text=f"θ={int(angle_deg)}°",
                start_pos=(origin_x + 35.0, origin_y - 12.0),
                font_size=24.0,
                color=(80, 80, 95),
                start_time=t_ramp,
                end_time=t_ramp + 0.3,
            )
        )

        t_block = t_ramp + 0.3
        mid_x = origin_x + base_w * 0.55
        mid_y = origin_y - height * 0.55
        bw = 50.0
        bh = 35.0

        cos_a = math.cos(rad)
        sin_a = math.sin(rad)
        def rot(lx, ly):
            return (mid_x + lx * cos_a + ly * sin_a, mid_y - lx * sin_a + ly * cos_a)

        c1 = rot(-bw/2, -bh)
        c2 = rot(bw/2, -bh)
        c3 = rot(bw/2, 0)
        c4 = rot(-bw/2, 0)

        block_pts = [
            StrokePoint(x=c1[0], y=c1[1], progress=0.0),
            StrokePoint(x=c2[0], y=c2[1], progress=0.25),
            StrokePoint(x=c3[0], y=c3[1], progress=0.5),
            StrokePoint(x=c4[0], y=c4[1], progress=0.75),
            StrokePoint(x=c1[0], y=c1[1], progress=1.0),
        ]
        paths.append(StrokePath(points=block_pts, color=color, width=3.2, start_time=t_block, end_time=t_block + 0.5))

        paths.extend(
            GlyphicHandwritingEngine.generate_text_strokes(
                text=mass_label,
                start_pos=(mid_x - 8.0, mid_y - bh * 0.6),
                font_size=26.0,
                color=color,
                start_time=t_block + 0.5,
                end_time=t_block + 0.8,
            )
        )

        t_forces = t_block + 0.8
        # Gravity force mg
        paths.extend(
            GlyphicHandwritingEngine.generate_arrow(
                x1=mid_x, y1=mid_y - bh/2,
                x2=mid_x, y2=mid_y - bh/2 + 70.0,
                color=accent_color,
                line_width=3.0,
                start_time=t_forces,
                end_time=t_forces + 0.5,
            )
        )
        paths.extend(
            GlyphicHandwritingEngine.generate_text_strokes(
                text="mg",
                start_pos=(mid_x + 8.0, mid_y - bh/2 + 65.0),
                font_size=24.0,
                color=accent_color,
                start_time=t_forces + 0.5,
                end_time=t_forces + 0.8,
            )
        )

        # Normal force N
        nx = mid_x - 60.0 * sin_a
        ny = mid_y - bh/2 - 60.0 * cos_a
        paths.extend(
            GlyphicHandwritingEngine.generate_arrow(
                x1=mid_x, y1=mid_y - bh/2,
                x2=nx, y2=ny,
                color=(35, 145, 60),
                line_width=3.0,
                start_time=t_forces + 0.8,
                end_time=end_time,
            )
        )
        paths.extend(
            GlyphicHandwritingEngine.generate_text_strokes(
                text="N",
                start_pos=(nx - 18.0, ny - 6.0),
                font_size=24.0,
                color=(35, 145, 60),
                start_time=end_time - 0.3,
                end_time=end_time,
            )
        )

        return paths

    @classmethod
    def generate_spring_mass(
        cls,
        origin_x: float,
        origin_y: float,
        spring_length: float = 240.0,
        mass_label: str = "m",
        color: Tuple[int, int, int] = (20, 50, 140),
        accent_color: Tuple[int, int, int] = (210, 35, 45),
        start_time: float = 0.0,
        end_time: float = 2.0,
    ) -> List[StrokePath]:
        """Draws a horizontal spring-mass harmonic oscillator attached to a fixed wall."""
        paths: List[StrokePath] = []
        tot = end_time - start_time

        # 1. Fixed vertical wall
        wall_pts = [
            StrokePoint(x=origin_x, y=origin_y - 60.0, progress=0.0),
            StrokePoint(x=origin_x, y=origin_y + 60.0, progress=1.0),
        ]
        paths.append(StrokePath(points=wall_pts, color=(60, 65, 75), width=3.5, start_time=start_time, end_time=start_time + tot * 0.2))

        # 2. Helical spring coils
        n_coils = 8
        coil_w = spring_length * 0.65
        coil_pts = [StrokePoint(x=origin_x, y=origin_y, progress=0.0)]
        for i in range(1, n_coils * 2):
            progress = i / float(n_coils * 2)
            cx = origin_x + progress * coil_w
            cy = origin_y + (20.0 if i % 2 == 1 else -20.0)
            coil_pts.append(StrokePoint(x=cx, y=cy, progress=progress))
        coil_end_x = origin_x + coil_w
        coil_pts.append(StrokePoint(x=coil_end_x, y=origin_y, progress=1.0))
        paths.append(StrokePath(points=coil_pts, color=(70, 75, 85), width=2.6, start_time=start_time + tot * 0.2, end_time=start_time + tot * 0.55))

        # Spring constant label k
        paths.extend(
            GlyphicHandwritingEngine.generate_text_strokes(
                text="k",
                start_pos=(origin_x + coil_w * 0.45, origin_y - 32.0),
                font_size=24.0,
                color=(70, 75, 85),
                start_time=start_time + tot * 0.55,
                end_time=start_time + tot * 0.65,
            )
        )

        # 3. Block of mass m
        bw = 60.0
        bh = 50.0
        bx = coil_end_x
        by = origin_y - bh / 2.0
        b_pts = [
            StrokePoint(x=bx, y=by, progress=0.0),
            StrokePoint(x=bx + bw, y=by, progress=0.25),
            StrokePoint(x=bx + bw, y=by + bh, progress=0.5),
            StrokePoint(x=bx, y=by + bh, progress=0.75),
            StrokePoint(x=bx, y=by, progress=1.0),
        ]
        paths.append(StrokePath(points=b_pts, color=color, width=3.2, start_time=start_time + tot * 0.65, end_time=start_time + tot * 0.85))

        paths.extend(
            GlyphicHandwritingEngine.generate_text_strokes(
                text=mass_label,
                start_pos=(bx + bw * 0.35, by + bh * 0.65),
                font_size=26.0,
                color=color,
                start_time=start_time + tot * 0.85,
                end_time=end_time,
            )
        )

        return paths

    @classmethod
    def generate_fbd(
        cls,
        cx: float,
        cy: float,
        mass_label: str = "m",
        color: Tuple[int, int, int] = (20, 50, 140),
        accent_color: Tuple[int, int, int] = (210, 35, 45),
        start_time: float = 0.0,
        end_time: float = 2.4,
    ) -> List[StrokePath]:
        """Draws a Free-Body Diagram (FBD) for a block with normal, gravity, applied force, and friction."""
        paths: List[StrokePath] = []
        tot = end_time - start_time

        bw, bh = 70.0, 50.0
        # Block
        b_pts = [
            StrokePoint(x=cx - bw/2, y=cy - bh/2, progress=0.0),
            StrokePoint(x=cx + bw/2, y=cy - bh/2, progress=0.25),
            StrokePoint(x=cx + bw/2, y=cy + bh/2, progress=0.5),
            StrokePoint(x=cx - bw/2, y=cy + bh/2, progress=0.75),
            StrokePoint(x=cx - bw/2, y=cy - bh/2, progress=1.0),
        ]
        paths.append(StrokePath(points=b_pts, color=color, width=3.2, start_time=start_time, end_time=start_time + tot * 0.3))

        paths.extend(
            GlyphicHandwritingEngine.generate_text_strokes(
                text=mass_label,
                start_pos=(cx - 8.0, cy + 8.0),
                font_size=26.0,
                color=color,
                start_time=start_time + tot * 0.3,
                end_time=start_time + tot * 0.45,
            )
        )

        # Force Up: Normal N
        paths.extend(GlyphicHandwritingEngine.generate_arrow(
            x1=cx, y1=cy - bh/2, x2=cx, y2=cy - bh/2 - 70.0,
            color=(35, 145, 60), line_width=2.8,
            start_time=start_time + tot * 0.45, end_time=start_time + tot * 0.6
        ))
        paths.extend(GlyphicHandwritingEngine.generate_text_strokes(
            text="N", start_pos=(cx + 8.0, cy - bh/2 - 60.0), font_size=22.0, color=(35, 145, 60),
            start_time=start_time + tot * 0.6, end_time=start_time + tot * 0.7
        ))

        # Force Down: mg
        paths.extend(GlyphicHandwritingEngine.generate_arrow(
            x1=cx, y1=cy + bh/2, x2=cx, y2=cy + bh/2 + 70.0,
            color=accent_color, line_width=2.8,
            start_time=start_time + tot * 0.7, end_time=start_time + tot * 0.8
        ))
        paths.extend(GlyphicHandwritingEngine.generate_text_strokes(
            text="mg", start_pos=(cx + 8.0, cy + bh/2 + 65.0), font_size=22.0, color=accent_color,
            start_time=start_time + tot * 0.8, end_time=start_time + tot * 0.85
        ))

        # Force Right: F (applied)
        paths.extend(GlyphicHandwritingEngine.generate_arrow(
            x1=cx + bw/2, y1=cy, x2=cx + bw/2 + 70.0, y2=cy,
            color=(20, 50, 140), line_width=2.8,
            start_time=start_time + tot * 0.85, end_time=start_time + tot * 0.92
        ))
        paths.extend(GlyphicHandwritingEngine.generate_text_strokes(
            text="F", start_pos=(cx + bw/2 + 65.0, cy - 8.0), font_size=22.0, color=(20, 50, 140),
            start_time=start_time + tot * 0.92, end_time=start_time + tot * 0.96
        ))

        # Force Left: fk (friction)
        paths.extend(GlyphicHandwritingEngine.generate_arrow(
            x1=cx - bw/2, y1=cy, x2=cx - bw/2 - 60.0, y2=cy,
            color=(180, 80, 20), line_width=2.8,
            start_time=start_time + tot * 0.96, end_time=end_time
        ))
        paths.extend(GlyphicHandwritingEngine.generate_text_strokes(
            text="fₖ", start_pos=(cx - bw/2 - 75.0, cy - 8.0), font_size=22.0, color=(180, 80, 20),
            start_time=end_time - 0.1, end_time=end_time
        ))

        return paths

    @classmethod
    def generate_pendulum(
        cls,
        pivot_x: float,
        pivot_y: float,
        length: float = 180.0,
        angle_deg: float = 25.0,
        color: Tuple[int, int, int] = (20, 50, 140),
        accent_color: Tuple[int, int, int] = (210, 35, 45),
        start_time: float = 0.0,
        end_time: float = 2.0,
    ) -> List[StrokePath]:
        """Draws a simple pendulum with ceiling support, string, angle theta, and mass bob."""
        paths: List[StrokePath] = []
        tot = end_time - start_time
        rad = math.radians(angle_deg)

        # Ceiling
        ceil_pts = [
            StrokePoint(x=pivot_x - 40.0, y=pivot_y, progress=0.0),
            StrokePoint(x=pivot_x + 40.0, y=pivot_y, progress=1.0),
        ]
        paths.append(StrokePath(points=ceil_pts, color=(60, 65, 75), width=3.0, start_time=start_time, end_time=start_time + tot * 0.2))

        # Vertical dashed reference line
        v_ref = [
            StrokePoint(x=pivot_x, y=pivot_y, progress=0.0),
            StrokePoint(x=pivot_x, y=pivot_y + length, progress=1.0),
        ]
        paths.append(StrokePath(points=v_ref, color=(160, 165, 175), width=1.8, start_time=start_time + tot * 0.2, end_time=start_time + tot * 0.4))

        # Bob position
        bob_x = pivot_x + length * math.sin(rad)
        bob_y = pivot_y + length * math.cos(rad)

        # String
        string_pts = [
            StrokePoint(x=pivot_x, y=pivot_y, progress=0.0),
            StrokePoint(x=bob_x, y=bob_y, progress=1.0),
        ]
        paths.append(StrokePath(points=string_pts, color=(50, 55, 65), width=2.4, start_time=start_time + tot * 0.4, end_time=start_time + tot * 0.65))

        # Angle arc
        arc_r = 50.0
        arc_pts = []
        for i in range(12):
            t = i / 11.0
            ang = math.pi/2 - t * rad
            arc_pts.append(StrokePoint(x=pivot_x + arc_r * math.cos(ang), y=pivot_y + arc_r * math.sin(ang), progress=t))
        paths.append(StrokePath(points=arc_pts, color=(90, 95, 105), width=1.8, start_time=start_time + tot * 0.65, end_time=start_time + tot * 0.75))
        paths.extend(GlyphicHandwritingEngine.generate_text_strokes(
            text="θ", start_pos=(pivot_x + 12.0, pivot_y + 42.0), font_size=20.0, color=(90, 95, 105),
            start_time=start_time + tot * 0.75, end_time=start_time + tot * 0.8
        ))

        # Bob circle
        bob_r = 16.0
        b_pts = []
        for i in range(25):
            t = i / 24.0
            ang = t * (2.0 * math.pi + 0.1)
            b_pts.append(StrokePoint(x=bob_x + bob_r * math.cos(ang), y=bob_y + bob_r * math.sin(ang), progress=t))
        paths.append(StrokePath(points=b_pts, color=color, width=3.0, start_time=start_time + tot * 0.8, end_time=start_time + tot * 0.92))

        # Gravity arrow mg
        paths.extend(GlyphicHandwritingEngine.generate_arrow(
            x1=bob_x, y1=bob_y + bob_r, x2=bob_x, y2=bob_y + bob_r + 45.0,
            color=accent_color, line_width=2.5,
            start_time=start_time + tot * 0.92, end_time=end_time
        ))
        paths.extend(GlyphicHandwritingEngine.generate_text_strokes(
            text="mg", start_pos=(bob_x + 6.0, bob_y + bob_r + 42.0), font_size=20.0, color=accent_color,
            start_time=end_time - 0.1, end_time=end_time
        ))

        return paths

    @classmethod
    def generate_circle_with_radius(
        cls,
        cx: float,
        cy: float,
        radius: float = 80.0,
        radius_label: str = "r",
        color: Tuple[int, int, int] = (20, 50, 140),
        accent_color: Tuple[int, int, int] = (210, 35, 45),
        start_time: float = 0.0,
        end_time: float = 1.8,
    ) -> List[StrokePath]:
        """Draws circle with center dot, radius line, and radius label."""
        paths: List[StrokePath] = []
        tot_time = end_time - start_time

        c_pts = []
        for i in range(40):
            t = i / 39.0
            ang = t * (2.0 * math.pi + 0.1)
            c_pts.append(StrokePoint(x=cx + radius * math.cos(ang), y=cy + radius * math.sin(ang), progress=t))
        paths.append(StrokePath(points=c_pts, color=color, width=3.5, start_time=start_time, end_time=start_time + tot_time * 0.5))

        dot = [StrokePoint(x=cx - 2, y=cy - 2, progress=0.0), StrokePoint(x=cx + 2, y=cy + 2, progress=1.0)]
        paths.append(StrokePath(points=dot, color=accent_color, width=5.0, start_time=start_time + tot_time * 0.5, end_time=start_time + tot_time * 0.6))

        r_line = [StrokePoint(x=cx, y=cy, progress=0.0), StrokePoint(x=cx + radius, y=cy, progress=1.0)]
        paths.append(StrokePath(points=r_line, color=accent_color, width=2.8, start_time=start_time + tot_time * 0.6, end_time=start_time + tot_time * 0.8))

        paths.extend(
            GlyphicHandwritingEngine.generate_text_strokes(
                text=radius_label,
                start_pos=(cx + radius * 0.4, cy - 14.0),
                font_size=28.0,
                color=accent_color,
                start_time=start_time + tot_time * 0.8,
                end_time=end_time,
            )
        )

        return paths

    @classmethod
    def generate_block_on_surface(
        cls,
        cx: float,
        cy: float,
        bw: float = 90.0,
        bh: float = 60.0,
        mass_label: str = "m",
        color: Tuple[int, int, int] = (20, 50, 140),
        accent_color: Tuple[int, int, int] = (210, 35, 45),
        start_time: float = 0.0,
        end_time: float = 1.8,
    ) -> List[StrokePath]:
        """Draws a physical block resting on a horizontal ground surface."""
        paths: List[StrokePath] = []
        tot = end_time - start_time

        # Ground line & hatch marks
        ground_y = cy + bh / 2.0
        g_line = [
            StrokePoint(x=cx - bw * 1.5, y=ground_y, progress=0.0),
            StrokePoint(x=cx + bw * 1.5, y=ground_y, progress=1.0),
        ]
        paths.append(StrokePath(points=g_line, color=(70, 75, 85), width=2.8, start_time=start_time, end_time=start_time + tot * 0.25))

        # Ground diagonal hatches
        for hx in range(int(cx - bw * 1.3), int(cx + bw * 1.3), 16):
            paths.append(StrokePath(
                points=[StrokePoint(x=hx, y=ground_y, progress=0.0), StrokePoint(x=hx - 10.0, y=ground_y + 10.0, progress=1.0)],
                color=(160, 165, 175), width=1.5, start_time=start_time + tot * 0.25, end_time=start_time + tot * 0.4
            ))

        # Block rectangle
        bx = cx - bw / 2.0
        by = cy - bh / 2.0
        b_pts = [
            StrokePoint(x=bx, y=by, progress=0.0),
            StrokePoint(x=bx + bw, y=by, progress=0.25),
            StrokePoint(x=bx + bw, y=by + bh, progress=0.5),
            StrokePoint(x=bx, y=by + bh, progress=0.75),
            StrokePoint(x=bx, y=by, progress=1.0),
        ]
        paths.append(StrokePath(points=b_pts, color=color, width=3.4, start_time=start_time + tot * 0.4, end_time=start_time + tot * 0.8))

        # Mass label
        paths.extend(
            GlyphicHandwritingEngine.generate_text_strokes(
                text=mass_label,
                start_pos=(cx - 10.0, cy + 8.0),
                font_size=28.0,
                color=color,
                start_time=start_time + tot * 0.8,
                end_time=end_time,
            )
        )
        return paths

    @classmethod
    def generate_force_normal(
        cls,
        cx: float,
        cy: float,
        bh: float = 60.0,
        label: str = "N",
        color: Tuple[int, int, int] = (35, 145, 60),
        start_time: float = 0.0,
        end_time: float = 1.0,
    ) -> List[StrokePath]:
        """Incremental annotation: Adds Normal Force N pointing UP from the block."""
        paths: List[StrokePath] = []
        top_y = cy - bh / 2.0
        paths.extend(
            GlyphicHandwritingEngine.generate_arrow(
                x1=cx, y1=top_y, x2=cx, y2=top_y - 75.0,
                color=color, line_width=3.2,
                start_time=start_time, end_time=start_time + (end_time - start_time) * 0.7,
            )
        )
        paths.extend(
            GlyphicHandwritingEngine.generate_text_strokes(
                text=label,
                start_pos=(cx + 10.0, top_y - 65.0),
                font_size=26.0,
                color=color,
                start_time=start_time + (end_time - start_time) * 0.7,
                end_time=end_time,
            )
        )
        return paths

    @classmethod
    def generate_force_gravity(
        cls,
        cx: float,
        cy: float,
        bh: float = 60.0,
        label: str = "mg",
        color: Tuple[int, int, int] = (210, 35, 45),
        start_time: float = 0.0,
        end_time: float = 1.0,
    ) -> List[StrokePath]:
        """Incremental annotation: Adds Gravity Force mg pointing DOWN from the block."""
        paths: List[StrokePath] = []
        bot_y = cy + bh / 2.0
        paths.extend(
            GlyphicHandwritingEngine.generate_arrow(
                x1=cx, y1=bot_y, x2=cx, y2=bot_y + 75.0,
                color=color, line_width=3.2,
                start_time=start_time, end_time=start_time + (end_time - start_time) * 0.7,
            )
        )
        paths.extend(
            GlyphicHandwritingEngine.generate_text_strokes(
                text=label,
                start_pos=(cx + 10.0, bot_y + 70.0),
                font_size=26.0,
                color=color,
                start_time=start_time + (end_time - start_time) * 0.7,
                end_time=end_time,
            )
        )
        return paths

    @classmethod
    def generate_force_friction(
        cls,
        cx: float,
        cy: float,
        bw: float = 90.0,
        bh: float = 60.0,
        label: str = "fₖ",
        color: Tuple[int, int, int] = (195, 80, 20),
        start_time: float = 0.0,
        end_time: float = 1.0,
    ) -> List[StrokePath]:
        """Incremental annotation: Adds Friction Force f_k pointing LEFT along surface contact."""
        paths: List[StrokePath] = []
        contact_x = cx - bw / 2.0
        contact_y = cy + bh / 2.0 - 4.0
        paths.extend(
            GlyphicHandwritingEngine.generate_arrow(
                x1=contact_x, y1=contact_y, x2=contact_x - 75.0, y2=contact_y,
                color=color, line_width=3.2,
                start_time=start_time, end_time=start_time + (end_time - start_time) * 0.7,
            )
        )
        paths.extend(
            GlyphicHandwritingEngine.generate_text_strokes(
                text=label,
                start_pos=(contact_x - 90.0, contact_y - 12.0),
                font_size=24.0,
                color=color,
                start_time=start_time + (end_time - start_time) * 0.7,
                end_time=end_time,
            )
        )
        return paths

    @classmethod
    def generate_force_applied(
        cls,
        cx: float,
        cy: float,
        bw: float = 90.0,
        label: str = "F",
        color: Tuple[int, int, int] = (20, 50, 140),
        start_time: float = 0.0,
        end_time: float = 1.0,
    ) -> List[StrokePath]:
        """Incremental annotation: Adds Applied Force F pulling RIGHT."""
        paths: List[StrokePath] = []
        right_x = cx + bw / 2.0
        paths.extend(
            GlyphicHandwritingEngine.generate_arrow(
                x1=right_x, y1=cy, x2=right_x + 75.0, y2=cy,
                color=color, line_width=3.2,
                start_time=start_time, end_time=start_time + (end_time - start_time) * 0.7,
            )
        )
        paths.extend(
            GlyphicHandwritingEngine.generate_text_strokes(
                text=label,
                start_pos=(right_x + 80.0, cy - 8.0),
                font_size=26.0,
                color=color,
                start_time=start_time + (end_time - start_time) * 0.7,
                end_time=end_time,
            )
        )
        return paths
