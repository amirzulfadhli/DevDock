import unittest

from PySide6.QtWidgets import QApplication, QWidget
from devdock.workspace import DashboardWorkspace

class TestWorkspace(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    #setup
    def setUp(self):
        self.workspace = DashboardWorkspace()

        self.workspace.registerWidget(
            "numeric", "temperature", QWidget()
        )

        self.workspace.registerWidget(
            "numeric", "humidity", QWidget()
        )

    #quit
    def tearDown(self):
        self.workspace.close()
        self.workspace.deleteLater()

    #swap when locked
    def test_swap_widget_locked(self):
        self.workspace.editMode = False

        order = list(self.workspace.widgets)

        result = self.workspace.swapWidgets(
            "numeric:temperature", "numeric:humidity"
        )

        self.assertFalse(result)
        self.assertEqual(list(self.workspace.widgets), order)

    #swap when unlocked
    def test_swap_widget_unlocked(self):
        self.workspace.editMode = True

        result = self.workspace.swapWidgets(
            "numeric:temperature", "numeric:humidity"
        )

        self.assertTrue(result)
        self.assertEqual(
            list(self.workspace.widgets), 
            ["numeric:humidity", "numeric:temperature"]
            )

    #resize when locked
    def test_resize_widget_locked(self):
        self.workspace.editMode = False

        result = self.workspace.resizeWidget(
            "numeric:temperature", 2, 2
        )

        widget = self.workspace.getWidget("numeric:temperature")

        self.assertFalse(result)
        self.assertEqual(widget["rowSpan"], 1)
        self.assertEqual(widget["columnSpan"], 1)

    #resize when unlocked
    def test_resize_widget_unlocked(self):
        self.workspace.editMode = True

        result = self.workspace.resizeWidget(
            "numeric:temperature", 3, 1
        )

        widget = self.workspace.getWidget("numeric:temperature")

        self.assertTrue(result)
        self.assertEqual(widget["rowSpan"], 3)
        self.assertEqual(widget["columnSpan"], 1)
    
    #max row span
    def test_max_row_span(self):
        self.workspace.editMode = True

        result = self.workspace.resizeWidget(
            "numeric:temperature", 10, 1
        )

        widget = self.workspace.getWidget("numeric:temperature")

        self.assertTrue(result)
        self.assertEqual(widget["rowSpan"], 3)

    #max column span
    def test_max_column_span(self):
        self.workspace.editMode = True

        result = self.workspace.resizeWidget(
            "numeric:temperature", 1, 10
        )

        widget = self.workspace.getWidget("numeric:temperature")

        self.assertTrue(result)
        self.assertEqual(widget["columnSpan"], 3)

    #min widget span
    def test_min_widget_span(self):
        self.workspace.editMode = True

        result = self.workspace.resizeWidget(
            "numeric:temperature", 0, 1
        )

        widget = self.workspace.getWidget("numeric:temperature")

        self.assertEqual(widget["rowSpan"], 1)
        self.assertEqual(widget["columnSpan"], 1)

    #resize non exist widget
    def test_resize_non_exist_widget(self):
        self.workspace.editMode = True

        result = self.workspace.resizeWidget(
            "numeric:non", 2, 1
        )

        self.assertFalse(result)

if __name__ == "__main__":
    unittest.main()