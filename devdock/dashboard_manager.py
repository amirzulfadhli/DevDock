from PySide6.QtWidgets import QMenu
from PySide6.QtCore import Qt

from devdock.dashboard import buildGraph, buildNumericCard, buildGauge
from devdock.widget_container import DashboardWidget

class DashboardManager:
    def __init__(self, workspace, sensorHistories):
        self.workspace = workspace
        self.sensorHistories = sensorHistories

        self.dynamicGraphs = {}
        self.numericCards = {}
        self.gaugeWidgets = {}

    # line graph
    def createSensorGraph(self, sensorName):
        graph, curve = buildGraph(sensorName)

        plotMenu = graph.getPlotItem().getViewBox().getMenu(None)

        hideAction = plotMenu.addAction("Hide Graph")
        hideAction.triggered.connect(
            lambda: self.hideSensorGraph(sensorName)
        )

        self.dynamicGraphs[sensorName] = {
            "graph": graph,
            "curve": curve
        }

        menu = plotMenu

        removeAction = menu.addAction("Remove Graph")
        removeAction.triggered.connect(lambda: self.removeLineGraph(sensorName))

        return graph

    def hideSensorGraph(self, sensorName):
        if not self.workspace.editMode:
            return

        widgetInfo = self.workspace.getWidget(
            f"graph:{sensorName}"
        )

        if widgetInfo is not None:
            widgetInfo["widget"].hide()

    def removeLineGraph(self, sensorName):
        if not self.workspace.editMode:
            return

        if sensorName not in self.dynamicGraphs:
            return

        self.dynamicGraphs.pop(sensorName)

        widgetId = f"graph:{sensorName}"

        self.workspace.unregisterWidget(widgetId) 

    # numeric card
    def createNumericCard(self, sensorName):
        card, valueLabel = buildNumericCard(sensorName)

        card.setContextMenuPolicy(
            Qt.ContextMenuPolicy.CustomContextMenu
        )

        def showCardMenu(position):
            menu = QMenu(card)

            removeAction = menu.addAction("Remove Card")

            selectedAction = menu.exec(
                card.mapToGlobal(position)
            )

            if selectedAction == removeAction:
                self.removeNumericCard(sensorName)
            
        card.customContextMenuRequested.connect(showCardMenu)

        widgetId = f"numeric:{sensorName}"

        container = DashboardWidget(
            widgetId,
            sensorName.replace("_"," ").title(),
            card
        )

        self.workspace.registerWidget(
            "numeric",
            sensorName,
            container
        )

        self.numericCards[sensorName] = {
            "card": card,
            "valueLabel": valueLabel
        }
    
    def removeNumericCard(self, sensorName):
        if not self.workspace.editMode:
            return 

        if sensorName not in self.numericCards:
            return

        self.numericCards.pop(sensorName)

        widgetId = f"numeric:{sensorName}"

        self.workspace.unregisterWidget(widgetId)

    # gauge
    def createGauge(self, sensorName):
        card, valueLabel, gauge = buildGauge(sensorName)

        card.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)

        def showGaugeMenu(position):
            menu = QMenu(card)

            removeAction = menu.addAction("Remove Gauge")

            selectedAction = menu.exec(card.mapToGlobal(position))

            if selectedAction == removeAction:
                self.removeGauge(sensorName)
            
        card.customContextMenuRequested.connect(showGaugeMenu)

        widgetId = f"gauge:{sensorName}"

        container = DashboardWidget(
            widgetId,
            sensorName.replace("_", " ").title(),
            card
        )

        self.workspace.registerWidget(
            "gauge",
            sensorName,
            container
        )

        self.gaugeWidgets[sensorName] = {
            "card": card,
            "valueLabel": valueLabel,
            "gauge": gauge
        }

    def removeGauge(self, sensorName):
        if not self.workspace.editMode:
            return 
            
        if sensorName not in self.gaugeWidgets:
            return
        
        self.gaugeWidgets.pop(sensorName)

        widgetId = f"gauge:{sensorName}"

        self.workspace.unregisterWidget(widgetId)       