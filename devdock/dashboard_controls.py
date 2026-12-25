from PySide6.QtWidgets import (
    QMenu,
    QMessageBox,
    QInputDialog,
    QFileDialog
)
from PySide6.QtCore import QPoint

from devdock.widget_container import DashboardWidget
from devdock.configuration import saveConfiguration, loadConfiguration

class DashboardControls:
    def __init__(self, parent, manager):
        self.parent = parent
        self.manager = manager

    def showSensorManager(self, button):
        menu = QMenu(self.parent)

        if not self.manager.dynamicGraphs:
            action = menu.addAction("No dynamic sensors detected")
            action.setEnabled(False)

        for sensorName, graphInfo in self.manager.dynamicGraphs.items():
            action = menu.addAction(
                sensorName.replace("_", " ").title()
            )

            action.setCheckable(True)
            action.setChecked(
                not self.manager.workspace.getWidget(
                    f"graph:{sensorName}"
                )["widget"].isHidden()
            )

            action.triggered.connect(
                lambda checked, w = self.manager.workspace.getWidget(
                    f"graph:{sensorName}"
                )["widget"]: w.setVisible(checked)
            )

        menu.exec(
            button.mapToGlobal(
                QPoint(0, button.height())
            )
        )

    def addNumericCard(self):
        availableSensors = [
            sensorName
            for sensorName in self.manager.sensorHistories
            if sensorName not in self.manager.numericCards
        ]

        if not availableSensors:
            QMessageBox.information(
                self.parent,
                "Add Numeric Card",
                "No available sensors detected"
            )
            return

        sensorName, accepted = QInputDialog.getItem(
            self.parent,
            "Add Numeric Card",
            "Select a sensor:",
            availableSensors,
            0,
            False
        )

        if accepted and sensorName:
            self.manager.createNumericCard(sensorName)

            history = self.manager.sensorHistories[sensorName]

            if history["values"]:
                value = history["values"][-1]

                self.manager.numericCards[sensorName]["valueLabel"].setText(
                    f"{value:.2f}"
                )

    def addLineGraph(self):
        availableSensors = [
            sensorName
            for sensorName in self.manager.sensorHistories
            if sensorName not in self.manager.dynamicGraphs
        ]

        if not availableSensors:
            QMessageBox.information(
                self.parent,
                "Add Line Graph",
                "No available sensors detected"
            )
            return

        sensorName, accepted = QInputDialog.getItem(
            self.parent,
            "Add Line Graph",
            "Select a sensor:",
            availableSensors,
            0,
            False
        )

        if accepted and sensorName:
            graph = self.manager.createSensorGraph(sensorName)

            widgetId = f"graph:{sensorName}"

            container = DashboardWidget(
                widgetId,
                sensorName.replace("_", " ").title(),
                graph
            )

            self.manager.workspace.registerWidget(
                "graph",
                sensorName,
                container
            )

            history = self.manager.sensorHistories[sensorName]

            self.manager.dynamicGraphs[sensorName]["curve"].setData(
                history["times"],
                history["values"]
            )

    def addGauge(self):
        availableSensors = [
            sensorName
            for sensorName in self.manager.sensorHistories
            if sensorName not in self.manager.gaugeWidgets
        ]

        if not availableSensors:
            QMessageBox.information(
                self.parent,
                "Add Gauge",
                "No available sensors detected"
            )
            return

        sensorName, accepted = QInputDialog.getItem(
            self.parent,
            "Add Gauge",
            "Select a sensor:",
            availableSensors,
            0,
            False
        )

        if accepted and sensorName:
            self.manager.createGauge(sensorName)

            history = self.manager.sensorHistories.get(sensorName)

            if history and history["values"]:
                self.manager.updateGauge(sensorName, history["values"][-1])

    def showAddWidgetMenu(self, button):
        menu = QMenu(self.parent)

        graphAction = menu.addAction("Line Graph")
        graphAction.triggered.connect(self.addLineGraph)

        numericAction = menu.addAction("Numeric Card")
        numericAction.triggered.connect(self.addNumericCard)

        gaugeAction = menu.addAction("Gauge")
        gaugeAction.triggered.connect(self.addGauge)


        menu.addAction("Control Button")

        menu.exec(
            button.mapToGlobal(
                QPoint(0, button.height())
            )
        )

    def saveDashboardLayout(self):
        filePath, _ = QFileDialog.getSaveFileName(
            self.parent,
            "Save Dashboard Layout",
            "dashboard.json",
            "JSON Files (*.json)"
        )

        if not filePath:
            return
        
        if not filePath.lower().endswith(".json"):
            filePath += ".json"

        try:
            configuration = self.manager.workspace.exportConfiguration()

            saveConfiguration(filePath, configuration)

            QMessageBox.information(
                self.parent,
                "Layout Saved",
                "Dashboard layout saved successfully"
            )
        
        except OSError as error:
            QMessageBox.critical(
                self.parent,
                "Save Failed",
                str(error)
            )

    def loadDashboardLayout(self):
        if not self.manager.workspace.editMode:
            return

        filePath, _ = QFileDialog.getOpenFileName(
            self.parent,
            "Load Dashboard Layout",
            "",
            "JSON Files (*.json)"
        )

        if not filePath:
            return

        try:
            configuration = loadConfiguration(filePath)

            confirmation = QMessageBox.question(
                self.parent,
                "Load Layout",
                "Replace the current dashboard layout"
            )

            if confirmation != QMessageBox.StandardButton.Yes:
                return
            
            if self.manager.restoreDashboardLayout(configuration):
                QMessageBox.information(
                    self.parent,
                    "Layout Loaded",
                    "Dashboard layout loaded successfully"
                )
        
        except (OSError, ValueError) as error:
            QMessageBox.critical(
                self.parent,
                "Load Failed",
                str(error)
            )

    def resetDashboardLayout(self):
        if not self.manager.workspace.editMode:
            return

        confirmation = QMessageBox.question(
            self.parent,
            "Reset Dashboard Layout",
            "Remove all customizable dashboard widgets?"
        )

        if confirmation  != QMessageBox.StandardButton.Yes:
            return
        
        self.manager.clearDashboardLayout()