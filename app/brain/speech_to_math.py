import re
from typing import Tuple, Optional, Dict

class SpeechToMathNormalizer:
    """
    Translates spoken mathematical language (English, Hindi, Hinglish)
    into clean mathematical expressions and notation.
    Inspired by speech2latex and educational transcription parsers.
    """

    WORD_TO_DIGIT: Dict[str, str] = {
        "zero": "0", "shunya": "0",
        "one": "1", "ek": "1",
        "two": "2", "do": "2",
        "three": "3", "teen": "3",
        "four": "4", "char": "4",
        "five": "5", "paanch": "5",
        "six": "6", "chhah": "6", "che": "6",
        "seven": "7", "saat": "7",
        "eight": "8", "aath": "8",
        "nine": "9", "nau": "9",
        "ten": "10", "das": "10",
        "eleven": "11", "gyarah": "11",
        "twelve": "12", "barah": "12",
        "thirteen": "13", "terah": "13",
        "fourteen": "14", "chaudah": "14",
        "fifteen": "15", "pandrah": "15",
        "sixteen": "16", "solah": "16",
        "twenty": "20", "bees": "20",
        "twenty five": "25", "pachchis": "25",
        "thirty": "30", "tees": "30",
        "forty": "40", "chalis": "40",
        "forty five": "45", "paitalis": "45",
        "fifty": "50", "pachas": "50",
        "sixty": "60", "saath": "60",
        "seventy": "70", "sattar": "70",
        "eighty": "80", "assi": "80",
        "ninety": "90", "nabbe": "90",
        "hundred": "100", "sau": "100",
    }

    # Named physics & mathematical laws
    NAMED_FORMULAS = [
        (r"\b(pythagoras theorem|pythagorean theorem)\b", "a² + b² = c²"),
        (r"\b(newton'?s? second law|f equals m a|force equals mass times acceleration)\b", "F = m · a"),
        (r"\b(kinetic energy|k e)\b", "KE = ½ m v²"),
        (r"\b(potential energy|p e)\b", "PE = m · g · h"),
        (r"\b(momentum formula|momentum)\b", "p = m · v"),
        (r"\b(work done|work formula)\b", "W = F · d · cosθ"),
        (r"\b(first equation of motion|v equals u plus a t)\b", "v = u + a · t"),
        (r"\b(second equation of motion|s equals u t plus half a t square)\b", "s = u · t + ½ a · t²"),
        (r"\b(third equation of motion|v square minus u square equals two a s)\b", "v² - u² = 2as"),
        (r"\b(e equals m c square|mass energy equivalence)\b", "E = m c²"),
        (r"\b(gravitational force formula|universal law of gravitation)\b", "F = G · m₁ · m₂ / r²"),
        (r"\b(trigonometric identity|sin square theta plus cos square theta)\b", "sin²θ + cos²θ = 1"),
        (r"\b(ohms law|v equals i r)\b", "V = I · R"),
        (r"\b(friction force formula|fk equals mu into n|f_k equals mu n)\b", "f_k = μ · N"),
    ]

    OPERATOR_MAP = [
        # Equality & Assignment
        (r"\b(is equal to|equals to|equals|equal to|equal|gives|results in|barabar hai|barabar|ho gaya|hoga)\b", " = "),
        # Addition (only replace 'aur' if directly between numbers, e.g. '2 aur 3')
        (r"(\d+)\s+aur\s+(\d+)", r"\1 + \2"),
        (r"\b(plus|added to|jodo|jod)\b", " + "),
        # Subtraction
        (r"\b(minus|subtract|subtracted from|ghatao)\b", " - "),
        # Multiplication
        (r"\b(multiplied by|times|into|cross|guna)\b", " × "),
        # Division
        (r"\b(divided by|divide by|over|bata)\b", " / "),
        # Greater/less than
        (r"\b(is greater than or equal to|greater than equal to)\b", " >= "),
        (r"\b(is less than or equal to|less than equal to)\b", " <= "),
        (r"\b(is greater than|greater than)\b", " > "),
        (r"\b(is less than|less than)\b", " < "),
    ]

    MATH_FUNCTIONS = [
        # Fractions
        (r"\b(half|one by two|one half)\b", "½"),
        (r"\b(one third|one by three)\b", "⅓"),
        (r"\b(one fourth|one by four|quarter)\b", "¼"),
        # Powers
        (r"\b(whole square|whole squared)\b", ")²"),
        (r"\b(squared|square|ka square)\b", "²"),
        (r"\b(cubed|cube|ka cube)\b", "³"),
        (r"\b(to the power of|to the power|power)\s*(\d+)\b", r"^\2"),
        # Roots
        (r"\b(square root of|square root|root of|under root of|under root|root)\b", "√"),
        # Subscripts
        (r"\b([a-zA-Z])\s*(subscript\s*1|sub\s*1|one|1)\b", r"\1₁"),
        (r"\b([a-zA-Z])\s*(subscript\s*2|sub\s*2|two|2)\b", r"\1₂"),
        # Greek / common physics variables
        (r"\b(mu|friction coefficient|coefficient of friction)\b", "μ"),
        (r"\b(fk|f_k|friction force)\b", "f_k"),
        (r"\b(normal force|normal)\b", "N"),
        (r"\btheta\b", "θ"),
        (r"\balpha\b", "α"),
        (r"\bbeta\b", "β"),
        (r"\bgamma\b", "γ"),
        (r"\bpi\b", "π"),
        (r"\blambda\b", "λ"),
        (r"\bdelta\b", "Δ"),
        (r"\bomega\b", "ω"),
        # Common physics parameters
        (r"\bmass\b", "m"),
        (r"\bvelocity\b", "v"),
        (r"\bacceleration\b", "a"),
        (r"\b(m/s\^2|m/s2)\b", "m/s²"),
        # Derivatives
        (r"\b(derivative of|diff of)\s+([a-zA-Z0-9]+)\s+(with respect to|wrt)\s+([a-zA-Z0-9]+)\b", r"d\2/d\4"),
        (r"\bds by dt\b", "ds/dt"),
        (r"\bdx by dt\b", "dx/dt"),
        (r"\bdy by dx\b", "dy/dx"),
    ]

    @classmethod
    def normalize(cls, spoken_text: str) -> str:
        """
        Translates spoken mathematical speech into mathematical equation formatting.
        Example: "four plus two is equal to eleven" -> "4 + 2 = 11"
        Example: "mg is 100" -> "mg = 100"
        Example: "N is mg to normal 100" -> "N = mg = 100"
        Example: "mu is 0.2" -> "μ = 0.2"
        """
        text = spoken_text.strip().lower()

        # Check named formulas first
        for pattern, formula in cls.NAMED_FORMULAS:
            if re.search(pattern, text, flags=re.I):
                return formula

        # Remove polite filler words
        text = re.sub(r"\b(please|can you|write|likho|likh do|type|note that|solve|then|value)\b", "", text, flags=re.I).strip()

        # 1. Replace multi-word compound numbers first (e.g. "twenty five" -> 25)
        for w, digit in sorted(cls.WORD_TO_DIGIT.items(), key=lambda x: -len(x[0])):
            text = re.sub(rf"\b{re.escape(w)}\b", digit, text, flags=re.I)

        # 2. Physics & math shorthand variable patterns
        # Spoken variable assignments with "take / let / consider / man lo"
        text = re.sub(r"\b(?:let|take|consider|man lo)\s+mass\s*(?:be|is|=|as)?\s*(\d+(?:\.\d+)?(?:\s*kg)?)", r"m = \1", text, flags=re.I)
        text = re.sub(r"\b(?:let|take|consider|man lo)\s+m\s*(?:be|is|=|as)?\s*(\d+(?:\.\d+)?(?:\s*kg)?)", r"m = \1", text, flags=re.I)
        text = re.sub(r"\bfriction(?:\s+force)?\s+(?:is|equals?|barabar|hai)\s*(\d+(?:\.\d+)?(?:\s*n)?)", r"f_k = \1", text, flags=re.I)
        text = re.sub(r"\b(?:normal(?:\s+force)?|n)\s+(?:is|equals?|barabar|hai)\s*(\d+(?:\.\d+)?(?:\s*n)?)", r"N = \1", text, flags=re.I)

        # Multi-equality: "N = mg to normal bhi 100" -> "N = mg = 100"
        text = re.sub(
            r"\b([a-zA-Z_μ]+)\s*(?:=|is|barabar)\s*([a-zA-Z_μ]+)\s*(?:to|bhi|barabar|is)?\s*(?:[a-zA-Z_μ]+\s*(?:bhi|ho gaya)?)?\s*(?:=|is|barabar|ho gaya)?\s*(\d+(?:\.\d+)?(?:\s*[a-zA-Z/²^]+)?)",
            r"\1 = \2 = \3",
            text,
            flags=re.I
        )

        # Direct variable assignment: "mg is 100" / "mu is 0.2" / "mass is 5" / "v is 20"
        text = re.sub(
            r"\b(mg|mu|μ|f_k|fk|normal|mass|velocity|acceleration|m|a|v|x|y|z|d|r|t|θ)\s+(?:is|hai|ho gaya|rakho|le lo|equals?)\s+([0-9\.]+(?:\s*[a-zA-Z/²^]+)?)",
            r"\1 = \2",
            text,
            flags=re.I
        )

        # 3. Replace operators
        for pattern, repl in cls.OPERATOR_MAP:
            text = re.sub(pattern, repl, text, flags=re.I)

        # 4. Replace math functions, powers, and roots
        for pattern, repl in cls.MATH_FUNCTIONS:
            text = re.sub(pattern, repl, text, flags=re.I)

        # 5. Cleanup spacing around operators
        text = re.sub(r"\s*([=+\-×/<>])\s*", r" \1 ", text)
        text = re.sub(r"\s+", " ", text).strip()

        # 6. Fix parentheses if square root was mentioned with parentheses
        text = re.sub(r"√\s*\(\s*", "√(", text)
        text = re.sub(r"\(\s+", "(", text)
        text = re.sub(r"\s+\)", ")", text)

        # 7. Specific single variable cleanup
        text = re.sub(r"\b(f)\s*=\s*(m)\s*(a)\b", "F = m · a", text, flags=re.I)
        text = re.sub(r"\b(e)\s*=\s*(m)\s*(c)\s*²\b", "E = m c²", text, flags=re.I)

        # Remove trailing sentence garbage like "ho gaya", "bhi" if at the end of equation
        text = re.sub(r"\s+(?:ho gaya|bhi|hoga|hai)$", "", text, flags=re.I).strip()
        # Clean up any trailing hanging operators
        text = re.sub(r"\s*[=+\-×/<>]\s*$", "", text).strip()

        return text

    @classmethod
    def is_math_expression(cls, text: str) -> bool:
        """Checks if text contains mathematical equation content."""
        math_symbols = ["=", "+", "-", "×", "*", "/", "√", "²", "³", "^", "<", ">", "ds/dt", "dy/dx", "½", "θ", "π", "λ"]
        if any(sym in text for sym in math_symbols):
            return True
        # Check digit presence with operators
        if re.search(r"\d+\s*[\+\-\*/=]\s*\d+", text):
            return True
        return False
