from src.utils.helpers import distance

class EARCalculator:
    def ear(self, pts):
        # pts: [p1, p2, p3, p4, p5, p6]
        # EAR = (||p2-p6|| + ||p3-p5||) / (2 * ||p1-p4||)
        p1,p2,p3,p4,p5,p6 = pts
        num = distance(p2,p6) + distance(p3,p5)
        den = 2.0 * distance(p1,p4)
        if den == 0:
            return 0.0
        return num / den
