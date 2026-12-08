import unittest
from rendering_audit import annotate, inspect
class RenderingAudit(unittest.TestCase):
    def test_matrix(self):
        self.assertEqual(inspect(r'$$N=\begin{bmatrix}1&0\\0&1\end{bmatrix}$$'),set())
    def test_fraction(self):
        self.assertEqual(inspect(r'$V_{st}=\dfrac{1}{n}$'),set())
    def test_table(self):
        self.assertEqual(inspect('|x|1|2|\n|---|---|---|\n|f|2|3|'),set())
        self.assertIn('table_row_width',inspect('|x|1|2|\n|---|---|---|\n|f|2|'))
    def test_external(self):
        self.assertIn('external_reference_review',inspect('Cumulative Normal Distribution Table is given in Page No. 9'))
    def test_unclosed(self):
        self.assertIn('unclosed_math_delimiter',inspect('value $x'))
    def test_immutable(self):
        q={'id':'a','text':r'$x_1$','answer':'A','options':['1','2'],'layout_review_required':True}
        r=annotate(q)
        self.assertEqual({k:v for k,v in r.items() if k!='rendering'},q)
        self.assertTrue(r['rendering']['math'])
        self.assertTrue(r['rendering']['review_required'])
