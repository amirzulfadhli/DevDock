from PySide6.QtWidgets import QMenu
from PySide6.QtCore import Qt

from devdock.dashboard import buildGraph, buildNumericCard, buildGauge
from devdock.widget_container import DashboardWidget

class DashboardManager:
    def __init__(self, workspace, sensorHistories):
        self.workspace = workspace
        self.sensorHistories = sensorHistories
        self.graphsPaused = False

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

    def updateDynamicGraphs(self):
        if self.graphsPaused:
            return
        
        for sensorName, graphInfo in self.dynamicGraphs.items():
            history = self.sensorHistories.get(sensorName)

            if not history or not history["values"]:
                continue

            times = history["times"]
            values= history["values"]

            graphInfo["curve"].setData(times, values)
            graphInfo["graph"].enableAutoRange(x = True, y = True)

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
    
    def updateNumericWidgets(self, numericFields):
        for sensorName, value in numericFields.items():
            self.updateGauge(sensorName, value)

            if sensorName in self.numericCards:
                self.numericCards[sensorName]["valueLabel"].setText(
                    f"{value:.2f}"
                )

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
    
    def updateGauge(self, sensorName, value):
        if sensorName not in self.gaugeWidgets:
            return

        gaugeInfo = self.gaugeWidgets[sensorName]
        gaugeInfo["valueLabel"].setText(f"{value:.2f}")

        gauge = gaugeInfo["gauge"]

        gaugeValue = max(gauge.minimum(), min(gauge.maximum(), int(value)))

        gauge.setValue(gaugeValue)

    def removeGauge(self, sensorName):
        if not self.workspace.editMode:
            return 

        if sensorName not in self.gaugeWidgets:
            return
        
        self.gaugeWidgets.pop(sensorName)

        widgetId = f"gauge:{sensorName}"

        self.workspace.unregisterWidget(widgetId) 

    # dashboard layout
    def clearDashboardLayout(self):
        if not self.workspace.editMode:
            return False

        for sensorName in list(self.numericCards.keys()):
            self.removeNumericCard(sensorName)
        
        for sensorName in list(self.dynamicGraphs.keys()):
           self.removeLineGraph(sensorName)

        for sensorName in list(self.gaugeWidgets.keys()):
            self.removeGauge(sensorName)

        return True

    def restoreDashboardLayout(self, configuration):
        if not self.workspace.editMode:
            return False

        self.clearDashboardLayout()

        for widgetInfo in configuration["widgets"]:
            widgetId = widgetInfo["id"]
            widgetType = widgetInfo["type"]
            sensorName = widgetInfo["sensor"]
            rowSpan = widgetInfo["rowSpan"]
            columnSpan = widgetInfo["columnSpan"]

            if widgetType == "numeric":
                self.createNumericCard(sensorName)

            elif widgetType == "gauge":
                self.createGauge(sensorName)

            elif widgetType == "graph":
                graph = self.createSensorGraph(sensorName)

                container = DashboardWidget(
                    widgetId,
                    sensorName.replace("_", " ").title(),
                    graph
                )

                self.workspace.registerWidget("graph", sensorName, container)
            
            self.workspace.resizeWidget(
                widgetId, rowSpan, columnSpan
            )

            if sensorName in self.sensorHistories:
                history = self.sensorHistories[sensorName]

                if history["values"]:
                    latestValue = history["values"][-1]

                    if widgetType == "numeric":
                        self.numericCards[sensorName]["valueLabel"].setText(
                            f"{latestValue:.2f}"
                        )

                    elif widgetType == "gauge":
                        self.updateGauge(sensorName, latestValue)

                    elif widgetType == "graph":
                        self.dynamicGraphs[sensorName]["curve"].setData(
                            history["times"],
                            history["values"]
                        )
        
        return True

    def resetDashboardValues(self):
        for cardInfo in self.numericCards.values():
            cardInfo["valueLabel"].setText("--")

        for gaugeInfo in self.gaugeWidgets.values():
            gaugeInfo["valueLabel"].setText("--")

            gauge = gaugeInfo["gauge"]
            gauge.reset()      