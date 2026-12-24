import sys
import json
import random
import serial
import time
import pyqtgraph as pg
from PySide6.QtWidgets import QApplication, QMainWindow, QLabel, QComboBox, QPushButton, QWidget, QVBoxLayout, QTextEdit, QHBoxLayout, QGridLayout, QLineEdit, QFileDialog, QMessageBox, QScrollArea, QMenu, QInputDialog, QProgressBar, QFormLayout, QDialog, QTableWidget, QTableWidgetItem, QAbstractItemView, QHeaderView
from PySide6.QtCore import Qt, QTimer, QPoint
from datetime import datetime
from serial.tools import list_ports

from devdock.dashboard import buildGraph, buildNumericCard, buildGauge
from devdock.simulator import generateSampleMessage
from devdock.telemetry import classifyNonJson, parseJson, processMessage, extractNumericFields, updateSensorHistories
from devdock.serial_manager import openSerialConnection, readAvailableLines, sendSerialLine, getAvailablePorts
from devdock.workspace import DashboardWorkspace
from devdock.widget_container import DashboardWidget
from devdock.configuration import saveConfiguration, loadConfiguration
from devdock.hardware.boards import getAvailableBoards, getBoard
from devdock.hardware.components import getAvailableComponents, getComponent
from devdock.hardware.compatibility import findPinsForComponentConnection, getElectricalWarnings, summarizeComponentCompatibility, recommendComponentPins
from devdock.csv_export import recordTelemetry, writeTelemetryCSV
from devdock.board_panel import showBoardInfo
from devdock.component_panel import showComponentInfo

app = QApplication(sys.argv)

window = QMainWindow()
window.setWindowTitle("DevDock")
window.resize(900, 600)

portSelector = QComboBox()
portSelector.addItems({"Select Port"})

connectButton = QPushButton("Connect")
connectButton.setEnabled(False)

clearButton = QPushButton("Clear Monitor")
refreshButton = QPushButton("Refresh Ports")
simulationButton = QPushButton("Start Simulation")

simulationSelector = QComboBox()

simulationSelector.addItems([
    "Environmental",
    "Electrical",
    "Distance",
    "Motion",
    "Light"
])

exportButton = QPushButton("Export Logs")
resetStatsButton = QPushButton("Reset Statistics")
resetGraphsButton = QPushButton("Reset Data")
pauseGraphsButton = QPushButton("Pause Graphs")
exportCsvButton = QPushButton("Export CSV")
clearRecordsButton = QPushButton("Clear CSV DATA")
sensorManagerButton = QPushButton("Sensor Manager")
addWidgetButton = QPushButton("+ Add Widget")
editLayoutButton = QPushButton("Lock Layout")
saveLayoutButton = QPushButton("Save Layout")
loadLayoutButton = QPushButton("Load Layout")
resetLayoutButton = QPushButton("Reset Layout")
boardInfoButton = QPushButton("Board Info")

graphsPaused = False

baudSelector = QComboBox()
baudSelector.addItems(["9600", "19200", "38400", "57600", "115200"])
baudSelector.setCurrentText("115200")

availablePorts = list_ports.comports()

container = QWidget()
layout = QVBoxLayout()

def exportLogs():
    logText = serialMonitor.toPlainText()

    if not logText.strip():
        return
    
    filePath, _ = QFileDialog.getSaveFileName(
        window, "Export Serial Logs", "devdock-logs.txt", "Text File (*.txt)"
    )

    if not filePath:
        return
    
    try:
        with open(filePath, "w", encoding = "utf-8") as file:
            file.write(logText)

        QMessageBox.information(
            window, "Export Complete", "Serial logs saved succesfully."
        )

    except OSError as error:
        QMessageBox.warning(
            window, "Export Failed", str(error)
        )

exportButton.clicked.connect(exportLogs)

def refreshPorts():
    portSelector.clear()
    portSelector.addItem("Select Port")
    portSelector.addItem("Virtual Loppback (Test)", "loop://")

    for port in getAvailablePorts():
        portSelector.addItem(port, port)

refreshButton.clicked.connect(refreshPorts)

def updateConnectButton():
    connectButton.setEnabled(portSelector.currentData() is not None)
    selectedPort = portSelector.currentText()

    if selectedPort == "Select Port":
        connectButton.setEnabled(False)
    else:
        connectButton.setEnabled(True)

portSelector.currentTextChanged.connect(updateConnectButton)

serialMonitor = QTextEdit()
serialMonitor.document().setMaximumBlockCount(1000)
serialMonitor.setReadOnly(True)
serialMonitor.setPlaceholderText("Waiting for serial data...")

clearButton.clicked.connect(serialMonitor.clear)

messageCounts = {
    "total": 0,
    "JSON": 0,
    "TEXT": 0,
    "INVALID JSON": 0
}

statsLabel = QLabel("Total: 0 | JSON: 0 | Text: 0 | Invalid: 0")

def resetStatistics():
    for key in messageCounts:
        messageCounts[key] = 0

    statsLabel.setText(
        "Total: 0 | JSON: 0 | Text: 0 | Invalid: 0"
    )

resetStatsButton.clicked.connect(resetStatistics)

def resetGraphs():
    global sessiontStart

    sessionStart = None 
    sensorHistories.clear()

    for graphInfo in dynamicGraphs.values():
        graphInfo["curve"].setData([], [])
    
    resetDashboardValues()
        
resetGraphsButton.clicked.connect(resetGraphs)

sensorHistories = {}

def updateNumericWidgets(numericFields):
    for sensorName, value in numericFields.items():
        updateGauge(sensorName, value)

        if sensorName in numericCards:
            numericCards[sensorName]["valueLabel"].setText(
                f"{value:.2f}"
            )

def updateDynamicGraphs():
    if graphsPaused:
        return
    
    for sensorName, graphInfo in dynamicGraphs.items():
        history = sensorHistories.get(sensorName)

        # if history and history["values"]:
        #     graphInfo["curve"].setData(
        #         history["times"],
        #         history["values"]
        #     )
        if not history or not history["values"]:
            continue

        times = history["times"]
        values= history["values"]

        graphInfo["curve"].setData(times, values)
        graphInfo["graph"].enableAutoRange(x = True, y = True)

def handleTelemetry(rawData):
    global sessionStart

    timestamp = datetime.now().strftime("%H:%M:%S")

    messageType, parseData = processMessage(rawData)

    if isinstance(parseData, dict):
        if sessionStart is None:
            sessionStart = time.monotonic()

        currentSample = round(time.monotonic() - sessionStart, 2)

        numericFields = extractNumericFields(parseData)

        updateNumericWidgets(numericFields)
        
        updateSensorHistories(
            sensorHistories,
            numericFields,
            currentSample
        )

        updateDynamicGraphs()

        recordTelemetry(telemetryRecords, timestamp, currentSample, numericFields)
    
    messageCounts["total"] += 1
    messageCounts[messageType] += 1

    statsLabel.setText(
        f"Total: {messageCounts['total']} |"
        f"JSON: {messageCounts['JSON']} |"
        f"Text: {messageCounts['TEXT']} |"
        f"Invalid: {messageCounts['INVALID JSON']}"
    )

    scrollBar = serialMonitor.verticalScrollBar()
    atBottom = scrollBar.value() >= scrollBar.maximum() - 2

    serialMonitor.append(f"[{timestamp}] [{messageType}] {rawData}")

    if atBottom:
        scrollBar.setValue(scrollBar.maximum())


def generateTelemetry():
    profile = simulationSelector.currentText()
    handleTelemetry(generateSampleMessage(profile))

telemetryTimer = QTimer()
telemetryTimer.timeout.connect(generateTelemetry)

def toggleSimulation():
    if telemetryTimer.isActive():
        telemetryTimer.stop()
        simulationButton.setText("Start Simulation")
        statusLabel.setText("Status: Disconnected")
    else:
        telemetryTimer.start(1000)
        simulationButton.setText("Stop Simulation")
        statusLabel.setText("Status: Simulation Active")

simulationButton.clicked.connect(toggleSimulation)

def exportTelemetryCSV():
    if not telemetryRecords:
        QMessageBox.warning(
            window,
            "No Data",
            "No telemetry records available"
        )
        return

    filePath, _ = QFileDialog.getSaveFileName(
        window,
        "Export Telemetry",
        "devdock-telemetry.csv",
        "CSV Files (*.csv)"
    )

    if not filePath:
        return

    try:
        writeTelemetryCSV(filePath, telemetryRecords)

        QMessageBox.information(
            window,
            "Export Complete",
            "Telemetry exported successfully"
        )
    
    except OSError as error:
        QMessageBox.warning(window, "Export Failed", str(error))
    
exportCsvButton.clicked.connect(exportTelemetryCSV)

def clearTelemetryRecords():
    if not telemetryRecords:
        return
    
    confirm = QMessageBox.question(
        window,
        "Clear History",
        "Delete all recorded telemetry data?"
    )

    if confirm == QMessageBox.StandardButton.Yes:
        telemetryRecords.clear()

clearRecordsButton.clicked.connect(clearTelemetryRecords)

def toggleGraphsPause():
    global graphsPaused

    graphsPaused = not graphsPaused

    if graphsPaused:
        pauseGraphsButton.setText("Resume Graphs")
    else:
        pauseGraphsButton.setText("Pause Graphs")

        updateDynamicGraphs()

pauseGraphsButton.clicked.connect(toggleGraphsPause)

statusLabel = QLabel("Status: Disconnected")

commandInput = QLineEdit()
commandInput.setPlaceholderText("Enter serial command...")

sendButton = QPushButton("Send")
sendButton.setEnabled(False)

sessionStart = None

graphsPaused = False

dynamicGraphs = {}
numericCards = {}
gaugeWidgets = {}

def createSensorGraph(sensorName):
    graph, curve = buildGraph(sensorName)

    plotMenu = graph.getPlotItem().getViewBox().getMenu(None)

    hideAction = plotMenu.addAction("Hide Graph")
    hideAction.triggered.connect(
        lambda: hideSensorGraph(sensorName)
    )

    dynamicGraphs[sensorName] = {
        "graph": graph,
        "curve": curve
    }

    menu = graph.getPlotItem().getViewBox().getMenu(None)

    removeAction = menu.addAction("RemoveGraph")
    removeAction.triggered.connect(lambda: removeLineGraph(sensorName))

    return graph

def hideSensorGraph(sensorName):
    if not dashboardWorkspace.editMode:
        return

    widgetInfo = dashboardWorkspace.getWidget(
        f"graph:{sensorName}"
    )

    if widgetInfo is not None:
        widgetInfo["widget"].hide()

def removeLineGraph(sensorName):
    if sensorName not in dynamicGraphs:
        return

    dynamicGraphs.pop(sensorName)

    widgetId = f"graph:{sensorName}"

    dashboardWorkspace.unregisterWidget(widgetId)

def createNumericCard(sensorName):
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
            removeNumericCard(sensorName)
        
    card.customContextMenuRequested.connect(showCardMenu)

    widgetId = f"numeric:{sensorName}"

    container = DashboardWidget(
        widgetId,
        sensorName.replace("_"," ").title(),
        card
    )

    dashboardWorkspace.registerWidget(
        "numeric",
        sensorName,
        container
    )

    numericCards[sensorName] = {
        "card": card,
        "valueLabel": valueLabel
    }

def createGauge(sensorName):
    card, valueLabel, gauge = buildGauge(sensorName)

    card.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)

    def showGaugeMenu(position):
        menu = QMenu(card)

        removeAction = menu.addAction("Remove Gauge")

        selectedAction = menu.exec(card.mapToGlobal(position))

        if selectedAction == removeAction:
            removeGauge(sensorName)
        
    card.customContextMenuRequested.connect(showGaugeMenu)

    widgetId = f"gauge:{sensorName}"

    container = DashboardWidget(
        widgetId,
        sensorName.replace("_", " ").title(),
        card
    )

    dashboardWorkspace.registerWidget(
        "gauge",
        sensorName,
        container
    )

    gaugeWidgets[sensorName] ={
        "card": card,
        "valueLabel": valueLabel,
        "gauge": gauge
    }

def removeGauge(sensorName):
    if sensorName not in gaugeWidgets:
        return
    
    gaugeWidgets.pop(sensorName)

    widgetId = f"gauge:{sensorName}"

    dashboardWorkspace.unregisterWidget(widgetId)

def clearDashboardLayout():
    if not dashboardWorkspace.editMode:
        return False

    for sensorName in list(numericCards.keys()):
        removeNumericCard(sensorName)
    
    for sensorName in list(dynamicGraphs.keys()):
        removeLineGraph(sensorName)

    for sensorName in list(gaugeWidgets.keys()):
        removeGauge(sensorName)

    return True

def restoreDashboardLayout(configuration):
    if not dashboardWorkspace.editMode:
        return False

    clearDashboardLayout()

    for widgetInfo in configuration["widgets"]:
        widgetId = widgetInfo["id"]
        widgetType = widgetInfo["type"]
        sensorName = widgetInfo["sensor"]
        rowSpan = widgetInfo["rowSpan"]
        columnSpan = widgetInfo["columnSpan"]

        if widgetType == "numeric":
            createNumericCard(sensorName)

        elif widgetType == "gauge":
            createGauge(sensorName)

        elif widgetType == "graph":
            graph = createSensorGraph(sensorName)

            container = DashboardWidget(
                widgetId,
                sensorName.replace("_", " ").title(),
                graph
            )

            dashboardWorkspace.registerWidget("graph", sensorName, container)
        
        dashboardWorkspace.resizeWidget(
            widgetId, rowSpan, columnSpan
        )

        if sensorName in sensorHistories:
            history = sensorHistories[sensorName]

            if history["values"]:
                latestValue = history["values"][-1]

                if widgetType == "numeric":
                    numericCards[sensorName]["valueLabel"].setText(
                        f"{latestvalue:.2f}"
                    )

                elif widgetType == "gauge":
                    updateGauge(sensorName, latestValue)

                elif widgetType == "graph":
                    dynamicGraphs[sensorName]["curve"].setData(
                        history["times"],
                        history["values"]
                    )
    
    return True

def updateGauge(sensorName, value):
    if sensorName not in gaugeWidgets:
        return

    gaugeInfo = gaugeWidgets[sensorName]
    gaugeInfo["valueLabel"].setText(f"{value:.2f}")

    gauge = gaugeInfo["gauge"]

    gaugeValue = max(gauge.minimum(), min(gauge.maximum(), int(value)))

    gauge.setValue(gaugeValue)

def resetDashboardValues():
    for cardInfo in numericCards.values():
        cardInfo["valueLabel"].setText("--")

    for gaugeInfo in gaugeWidgets.values():
        gaugeInfo["valueLabel"].setText("--")

        gauge = gaugeInfo["gauge"]
        gauge.reset()

def removeNumericCard(sensorName):
    if not dashboardWorkspace.editMode:
        return 

    if sensorName not in numericCards:
        return

    numericCards.pop(sensorName)

    widgetId = f"numeric:{sensorName}"

    dashboardWorkspace.unregisterWidget(widgetId)

def showSensorManager():
    menu = QMenu(window)

    if not dynamicGraphs:
        action = menu.addAction("No dynamic sensors detected")
        action.setEnabled(False)

    for sensorName, graphInfo in dynamicGraphs.items():
        graph = graphInfo["graph"]

        action = menu.addAction(
            sensorName.replace("_", " ").title()
        )

        action.setCheckable(True)
        action.setChecked(
            not dashboardWorkspace.getWidget(
                f"graph:{sensorname}"
            )["widget".isHidden]
        )

        action.triggered.connect(
            lambda checked, w = dashboardWorkspace.getWidget(
                f"graph:{sensorName}"
            )["widget"]: w.setVisible(checked)
        )

    menu.exec(
        sensorManagerButton.mapToGlobal(
            QPoint(0, sensorManagerButton.height())
        )
    )

sensorManagerButton.clicked.connect(showSensorManager)

def addNumericCard():
    availableSensors = [
        sensorName
        for sensorName in sensorHistories
        if sensorName not in numericCards
    ]

    if not availableSensors:
        QMessageBox.information(
            window,
            "Add Numeric Card",
            "No available sensors detected"
        )
        return

    sensorName, accepted = QInputDialog.getItem(
        window,
        "Add Numeric Card",
        "Select a sensor:",
        availableSensors,
        0,
        False
    )

    if accepted and sensorName:
        createNumericCard(sensorName)

        history = sensorHistories[sensorName]

        if history["values"]:
            value = history["values"][-1]

            numericCards[sensorName]["valueLabel"].setText(
                f"{value:.2f}"
            )

def addLineGraph():
    availableSensors = [
        sensorName
        for sensorName in sensorHistories
        if sensorName not in dynamicGraphs
    ]

    if not availableSensors:
        QMessageBox.information(
            window,
            "Add Line Graph",
            "No available sensors detected"
        )
        return

    sensorName, accepted = QInputDialog.getItem(
        window,
        "Add Line Graph",
        "Select a sensor:",
        availableSensors,
        0,
        False
    )

    if accepted and sensorName:
        graph = createSensorGraph(sensorName)

        widgetId = f"graph:{sensorName}"

        container = DashboardWidget(
            widgetId,
            sensorName.replace("_", " ").title(),
            graph
        )

        dashboardWorkspace.registerWidget(
            "graph",
            sensorName,
            container
        )

        history = sensorHistories[sensorName]

        dynamicGraphs[sensorName]["curve"].setData(
            history["times"],
            history["values"]
        )

def addGauge():
    availableSensors = [
        sensorName
        for sensorName in sensorHistories
        if sensorName not in gaugeWidgets
    ]

    if not availableSensors:
        QMessageBox.information(
            window,
            "Add Gauge",
            "No avaialable sensors detected"
        )
        return

    sensorName, accepted = QInputDialog.getItem(
        window,
        "Add Gauge",
        "Select a sensor:",
        availableSensors,
        0,
        False
    )

    if accepted and sensorName:
        createGauge(sensorName)

        history = sensorHistories.get(sensorName)

        if history and history["values"]:
            updateGauge(sensorName, history["values"][-1])

def showAddWidgetMenu():
    menu = QMenu(window)

    graphAction = menu.addAction("Line Graph")
    graphAction.triggered.connect(addLineGraph)

    numericAction = menu.addAction("Numeric Card")
    numericAction.triggered.connect(addNumericCard)

    gaugeAction = menu.addAction("Gauge")
    gaugeAction.triggered.connect(addGauge)


    menu.addAction("Control Button")

    menu.exec(
        addWidgetButton.mapToGlobal(
            QPoint(0, addWidgetButton.height())
        )
    )

def saveDashboardLayout():
    filePath, _ = QFileDialog.getSaveFileName(
        window,
        "Save Dashboard Layout",
        "dashboard.json",
        "JSON Files (*.json)"
    )

    if not filePath:
        return
    
    if not filePath.lower().endswith(".json"):
        filePath += ".json"

    try:
        configuration = dashboardWorkspace.exportConfiguration()

        saveConfiguration(filePath, configuration)

        QMessageBoxx.information(
            window,
            "Layout Saved",
            "Dashboard layout saved successfully"
        )
    
    except OSError as error:
        QMessageBox.critical(
            window,
            "Save Failed",
            str(error)
        )
    
saveLayoutButton.clicked.connect(saveDashboardLayout)

def loadDashboardLayout():
    if not dashboardWorkspace.editMode:
        return

    filePath, _ = QFileDialog.getOpenFileName(
        window,
        "Load Dashboard Layout",
        "",
        "JSON Files (*.json)"
    )

    if not filePath:
        return

    try:
        configuration = loadConfiguration(filePath)

        confirmation = QMessageBox.question(
            window,
            "Load Layout",
            "Replace the current dashboard layout"
        )

        if confirmation != QMessageBox.StandardButton.Yes:
            return
        
        if restoreDashboardLayout(configuration):
            QMessageBox.information(
                window,
                "Layout Loaded",
                "Dashboard layout loaded successfully"
            )
    
    except (OSError, ValueError) as error:
        QMessageBox.critical(
            window,
            "Load Failed",
            str(error)
        )

loadLayoutButton.clicked.connect(loadDashboardLayout)

def resetDashboardLayout():
    if not dashboardWorkspace.editMode:
        return

    confirmation = QMessageBox.question(
        window,
        "Reset Dashboard Layout",
        "Remove all customizable dashboard widgets?"
    )

    if confirmation  != QMessageBox.StandardButton.Yes:
        return
    
    clearDashboardLayout()

resetLayoutButton.clicked.connect(resetDashboardLayout)

def toggleEditMode():
    enabled = not dashboardWorkspace.editMode

    dashboardWorkspace.setEditMode(enabled)

    if enabled:
        editLayoutButton.setText("Lock Layout")
    else:
        editLayoutButton.setText("Edit Layout")

    addWidgetButton.setEnabled(enabled)
    sensorManagerButton.setEnabled(enabled)
    loadLayoutButton.setEnabled(enabled)
    resetLayoutButton.setEnabled(enabled)

boardSelector = QComboBox()

boardSelector.addItem("Select a board", None)

for board in getAvailableBoards():
    boardSelector.addItem(board.name, board.boardId)

def handleBoardSelection():
    boardId = boardSelector.currentData()

    boardInfoButton.setEnabled(False)

    if boardId is None:
        return

    board = getBoard(boardId)

    if board is None:
        return

    boardInfoButton.setEnabled(True)

boardSelector.currentIndexChanged.connect(handleBoardSelection)
    
editLayoutButton.clicked.connect(toggleEditMode)

def openBoardInfo():
    boardId = boardSelector.currentData()
    board = getBoard(boardId)

    showBoardInfo(window, board)

boardInfoButton.clicked.connect(openBoardInfo)

def openComponentInfo():
    componentId = componentSelector.currentData()

    if componentId is None:
        return
    
    component = getComponent(componentId)

    boardId = boardSelector.currentData()
    selectedBoard = getBoard(boardId) if boardId is not None else None

    showComponentInfo(window, component, selectedBoard)

addWidgetButton.clicked.connect(showAddWidgetMenu)

telemetryRecords = []

connectionLayout = QHBoxLayout()

connectionLayout.addWidget(QLabel("Port:"))
connectionLayout.addWidget(portSelector)
connectionLayout.addWidget(QLabel("Baud:"))
connectionLayout.addWidget(baudSelector)
connectionLayout.addWidget(refreshButton)
connectionLayout.addWidget(connectButton)

actionLayout = QHBoxLayout()

actionLayout.addWidget(simulationSelector)
actionLayout.addWidget(simulationButton)
actionLayout.addWidget(clearButton)
actionLayout.addWidget(exportButton)
actionLayout.addWidget(resetStatsButton)
actionLayout.addWidget(resetGraphsButton)
actionLayout.addWidget(pauseGraphsButton)
actionLayout.addWidget(exportCsvButton)
actionLayout.addWidget(clearRecordsButton)
actionLayout.addStretch()

dashboardActionLayout = QHBoxLayout()

dashboardActionLayout.addWidget(sensorManagerButton)
dashboardActionLayout.addWidget(addWidgetButton)
dashboardActionLayout.addWidget(editLayoutButton)
dashboardActionLayout.addWidget(saveLayoutButton)
dashboardActionLayout.addWidget(loadLayoutButton)
dashboardActionLayout.addWidget(resetLayoutButton)

hardwareLayout = QHBoxLayout()

boardLabel = QLabel("Board:")

boardInfoButton.setEnabled(False)

hardwareLayout.addWidget(boardLabel)
hardwareLayout.addWidget(boardSelector)
hardwareLayout.addWidget(boardInfoButton)
hardwareLayout.addStretch()

componentLabel = QLabel("Component:")

componentSelector = QComboBox()
componentSelector.addItem("Select a component", None)

for component in getAvailableComponents():
    componentSelector.addItem(
        component.name,
        component.componentId
    )

hardwareLayout.addWidget(componentLabel)
hardwareLayout.addWidget(componentSelector)

componentInfoButton = QPushButton("Component Info")
componentInfoButton.setEnabled(False)

hardwareLayout.addWidget(componentInfoButton)

componentInfoButton.clicked.connect(openComponentInfo)

def handleComponentSelection():
    componentId = componentSelector.currentData()

    componentInfoButton.setEnabled(False)

    if componentId is None:
        return

    component = getComponent(componentId)

    if component is None:
        return

    componentInfoButton.setEnabled(True)

componentSelector.currentIndexChanged.connect(handleComponentSelection)

commandLayout = QHBoxLayout()

commandLayout.addWidget(commandInput)
commandLayout.addWidget(sendButton)


layout.addLayout(connectionLayout)
layout.addLayout(hardwareLayout)
layout.addLayout(actionLayout)
layout.addLayout(dashboardActionLayout)
layout.addWidget(statusLabel)
layout.addWidget(statsLabel)
layout.addLayout(commandLayout)
layout.addWidget(serialMonitor, 1)

graphScrollArea = QScrollArea()
graphScrollArea.setWidgetResizable(True)

graphContainer = QWidget()
graphContainerLayout = QVBoxLayout()

graphLayout = QHBoxLayout()
dashboardWorkspace = DashboardWorkspace()

graphContainerLayout.addWidget(dashboardWorkspace)

graphContainer.setLayout(graphContainerLayout)

graphScrollArea.setWidget(graphContainer)

layout.addWidget(graphScrollArea, 3)

container.setLayout(layout)
window.setCentralWidget(container)

refreshPorts()

serialConnection = None
readBuffer = bytearray()
serialReadTimer = QTimer()

def disconnectSerial(status = "Status: Disconnected"):
    global serialConnection

    serialReadTimer.stop()

    try:
        if serialConnection is not None:
            serialConnection.close()

    except (serial.SerialException, OSError) as error:
        serialMonitor.append(f"[ERROR] Close Failed: {error}")

    finally:
        serialConnection = None
        readBuffer.clear()

        connectButton.setText("Connect")
        statusLabel.setText(status)

        portSelector.setEnabled(True)
        baudSelector.setEnabled(True)
        refreshButton.setEnabled(True)
        simulationSelector.setEnabled(True)
        simulationButton.setEnabled(True)
        sendButton.setEnabled(True)

def readSerialData():
    if serialConnection is None:
        return
    
    if not serialConnection.is_open:
        disconnectSerial("Status: Connection Lost")
        return
    
    try:
        messages = readAvailableLines(serialConnection, readBuffer)

    except (serial.SerialException, OSError) as error:
        serialMonitor.append(f"[ERROR] {error}")
        disconnectSerial("Status: Read Error")
        return
    
    for message  in messages:
        handleTelemetry(message)
    
serialReadTimer.timeout.connect(readSerialData)

def toggleConnection():
    global serialConnection

    if serialConnection is not None:
        disconnectSerial()
        return
    
    try:
        serialConnection = openSerialConnection(
           portSelector.currentData(),
           int(baudSelector.currentText())
        )
    
    except (serial.SerialException, OSError, ValueError) as error:
        serialConnection = None
        statusLabel.setText("Status: Connection Failed")
        serialMonitor.append(f"[ERROR] {error}")
        return
    
    if telemetryTimer.isActive():
        telemetryTimer.stop()
        simulationButton.setText("Start simulation")

    serialReadTimer.start(50)
    readBuffer.clear()

    connectButton.setText("Disconnect")
    statusLabel.setText(f"Status: Connected to {portSelector.currentText()}")
    portSelector.setEnabled(False)
    baudSelector.setEnabled(False)
    refreshButton.setEnabled(False)
    simulationSelector.setEnabled(False)
    simulationButton.setEnabled(False)
    sendButton.setEnabled(True)

    if portSelector.currentData() == "loop://":
        testData = generateSampleMessage(
            simulationSelector.currentText()
        ) + "\n"
        serialConnection.write(testData.encode("utf-8"))

def sendCommand():
    if serialConnection is None or not serialConnection.is_open:
        return
    
    command = commandInput.text()

    if not command:
        return

    try:
        sendSerialLine(serialConnection, command)
        commandInput.clear()

    except (serial.SerialException, OSError) as error:
        serialMonitor.append(f"[ERROR] Send failed: {error}")
        disconnectSerial("Status: Write Error")

sendButton.clicked.connect(sendCommand)
commandInput.returnPressed.connect(sendCommand)
connectButton.clicked.connect(toggleConnection)

window.show()
sys.exit(app.exec())