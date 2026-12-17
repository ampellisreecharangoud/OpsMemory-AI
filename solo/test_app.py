import unittest
from unittest.mock import patch
import app

class Demo(unittest.TestCase):
    def test_local(self):
        first = app.analyse("",app.FIRST,[])
        self.assertFalse(first["evidence"])
        app.resolve("",first,app.CAUSE,app.FIX,"resolved")
        self.assertIn("cleanup",app.search("",app.SECOND,[first])[0])
        self.assertFalse(app.search("","Broken image on homepage",[first]))
        self.assertNotIn("<script>",app.render([first],"<script>"))

    @patch("app.cloud")
    def test_cloud_simulated(self, call):
        call.side_effect = [{"results":[]},{"text":"Check pool"},{"success":True},
                            {"results":[{"id":"one","text":"Connection leak"}]},{"text":"Compare timing"}]
        first = app.analyse("dummy",app.FIRST,[])
        app.resolve("dummy",first,app.CAUSE,app.FIX,"resolved")
        self.assertIn("Connection leak",app.analyse("dummy",app.SECOND,[])["evidence"][0])
        self.assertEqual([c.args[1] for c in call.call_args_list],
            ["memories/recall","reflect","memories","memories/recall","reflect"])

    @patch("app.cloud",return_value={"success":False})
    def test_unconfirmed(self, call):
        first = app.analyse("",app.FIRST,[])
        with self.assertRaises(ValueError):
            app.resolve("dummy",first,app.CAUSE,app.FIX,"resolved")
        self.assertNotIn("record",first)

if __name__ == "__main__": unittest.main()
