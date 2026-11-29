import re
from typing import Tuple
from app.models.schemas import SubjectType

class SubjectRouter:
    """
    Classifies educational questions and teacher audio into the relevant subject
    domain to pick the appropriate symbolic or diagram generation tools.
    """

    @classmethod
    def classify(cls, text: str) -> Tuple[SubjectType, str]:
        text_lower = text.lower()

        # Math keywords
        math_keywords = [
            "distance", "coordinate", "points", "triangle", "geometry", "matrix",
            "integral", "derivative", "equation", "solve", "algebra", "root",
            "units", "find the distance", "quadrant", "slope"
        ]

        # Physics keywords
        physics_keywords = [
            "velocity", "displacement", "acceleration", "particle", "rest", "force",
            "momentum", "gravity", "mass", "friction", "kinetic", "potential",
            "current", "magnetic", "voltage", "resistance"
        ]

        # Chemistry keywords
        chemistry_keywords = [
            "molecule", "reaction", "acid", "base", "orbital", "bond", "benzene",
            "organic", "moles", "stoichiometry", "equilibrium", "solution", "ph"
        ]

        # Biology keywords
        biology_keywords = [
            "cell", "dna", "rna", "protein", "mitosis", "organism", "photosynthesis",
            "gene", "respiration", "enzyme", "ecosystem"
        ]

        # Score matches
        scores = {
            SubjectType.MATH: sum(1 for k in math_keywords if k in text_lower),
            SubjectType.PHYSICS: sum(1 for k in physics_keywords if k in text_lower),
            SubjectType.CHEMISTRY: sum(1 for k in chemistry_keywords if k in text_lower),
            SubjectType.BIOLOGY: sum(1 for k in biology_keywords if k in text_lower),
        }

        # Sub-topic deduction
        topic = "General Science"
        if "distance" in text_lower and "points" in text_lower:
            topic = "2D Coordinate Geometry - Distance Formula"
            scores[SubjectType.MATH] += 5
        elif "displacement" in text_lower or "velocity" in text_lower:
            topic = "Kinematics - Instantaneous Velocity & Rest"
            scores[SubjectType.PHYSICS] += 5

        best_subject = max(scores, key=scores.get)
        if scores[best_subject] == 0:
            best_subject = SubjectType.OTHER

        return best_subject, topic
