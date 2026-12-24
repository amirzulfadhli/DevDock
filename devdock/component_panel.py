import json

from PySide6.QtWidgets import (
    QApplication,  
    QLabel, 
    QPushButton, 
    QWidget, 
    QVBoxLayout,  
    QFileDialog, 
    QMessageBox, 
    QScrollArea,   
    QFormLayout, 
    QDialog, 
    QTableWidget, 
    QTableWidgetItem, 
    QHeaderView
)

from devdock.hardware.compatibility import (
    findPinsForComponentConnection,
    getElectricalWarnings,
    summarizeComponentCompatibility,
    recommendComponentPins
)

def showComponentInfo(parent, component, selectedBoard):

    if component is None:
        return

    dialog = QDialog(parent)
    dialog.setWindowTitle("Component Specifications")
    dialog.resize(800, 650)

    dialogLayout = QVBoxLayout(dialog)

    scrollArea = QScrollArea()
    scrollArea.setWidgetResizable(True)
    scrollArea.setFrameShape(QScrollArea.Shape.NoFrame)

    scrollContent = QWidget()
    contentLayout = QVBoxLayout(scrollContent)

    scrollArea.setWidget(scrollContent)
    dialogLayout.addWidget(scrollArea)

    def createSectionHeader(title):
        header = QLabel(title)

        header.setStyleSheet("""
            WLabel {
                color: #8ECDF8;
                font-size: 15px;
                font-weight: bold;
                padding-top: 12px;
                padding-bottom: 6px;
                border-bottom: 1px solid #3A4654;
            }
        """)

        return header

    formLayout = QFormLayout()

    formLayout.addRow(
        "Component:", QLabel(component.name)
    )
    formLayout.addRow(
        "Component ID:", QLabel(component.componentId)
    )
    formLayout.addRow(
        "Manufacturer:", QLabel(component.manufacturer)
    )
    formLayout.addRow(
        "Category:", QLabel(component.category)
    )
    formLayout.addRow(
        "Operating voltage:", QLabel(component.operatingVoltage)
    )
    formLayout.addRow(
        "Protocol:", QLabel(component.communicationProtocol)
    )
    formLayout.addRow(
        "Connections:", QLabel(str(len(component.pins)))
    )

    descriptionLabel = QLabel(component.description)
    descriptionLabel.setWordWrap(True)

    formLayout.addRow("Desciption", descriptionLabel)

    contentLayout.addWidget(
        createSectionHeader("COMPONENT SPECIFICATIONS")
    )

    contentLayout.addLayout(formLayout)

    summaryLabel = QLabel()
    summaryLabel.setWordWrap(True)

    if selectedBoard is None:
        summaryLabel.setText(
            "Compatiblity summary: Select a board first"
        )
    else:
        summary = summarizeComponentCompatibility(
            selectedBoard, component
        )

        summaryLabel.setText(
            f"Logical signal matches:"
            f"{summary['matchedConnections']}/"
            f"{summary['signalConnections']}\n"
            f"Known electrical warnings: {len(summary['warnings'])}\n"
            "Not a verified wiring or electrical safety assessment"
        )

    contentLayout.addWidget(
        createSectionHeader("GPIO PIN MAPPING")
    )

    contentLayout.addWidget(summaryLabel)

    safetySummaryLabel = QLabel()
    safetySummaryLabel.setWordWrap(True)

    if selectedBoard is not None:
        summary = summarizeComponentCompatibility(
            selectedBoard, component
        )

        if summary["warnings"]:
            safetySummaryLabel.setText("\n\n".join(summary["warnings"]))
            safetySummaryLabel.setStyleSheet("""
                QLabel {
                    color: #FFB4AB;
                    background-color: #3A2024;
                    border: 1px solid #8B454D;
                    border-radius: 6px;
                    padding: 10px;
                    font-weight: boled;
                }
            """)

            contentLayout.addWidget(safetySummaryLabel)

    recommendationTable = QTableWidget()
    recommendationTable.setColumnCount(2)

    recommendationTable.setHorizontalHeaderLabels([
        "Component Pin",
        "Recommended GPIO"
    ])

    recommendationTable.horizontalHeader().setSectionResizeMode(
        QHeaderView.ResizeMode.Stretch
    )

    recommendationTable.setEditTriggers(
        QTableWidget.EditTrigger.NoEditTriggers
    )

    if selectedBoard is None:
        recommendationTable.setRowCount(1)
        recommendationTable.setItem(
            0, 0, QTableWidgetItem("Select a board first")
        )
    else:
        recommendations = recommendComponentPins(
            selectedBoard,
            component
        )

        if recommendations is None:
            recommendationTable.setRowCount(1)
            recommendationTable.setItem(
                0, 0, QTableWidgetItem("No valid assignment")
            )
        elif not recommendations:
            recommendationTable.setRowCount(1)
            recommendationTable.setItem(
                0, 0, QTableWidgetItem("No GPIO signals required")
            )
        else:
            signalConnection = [
                pin for pin in component.pins
                if pin.pinId in recommendations
            ]

            recommendationTable.setRowCount(
                len(signalConnection)
            )

            for row, pin in enumerate(signalConnection):
                recommendationTable.setItem(
                    row, 0, QTableWidgetItem(pin.name)
                )

                recommendationTable.setItem(
                    row, 1,
                    QTableWidgetItem(
                        recommendations[pin.pinId]
                    )
                )

    recommendationTable.verticalHeader().setVisible(False)

    recommendationTable.setFixedHeight(
        recommendationTable.horizontalHeader().height()
        + recommendationTable.verticalHeader().defaultSectionSize()
        * recommendationTable.rowCount()
        + 4
    )

    formLayout.addRow(
        "Pin Recommendations:",
        recommendationTable
    )

    copyPinsButton = QPushButton("Copy Pin Mapping")

    def copyPinMapping():
        if selectedBoard is None:
            return

        recommendations = recommendComponentPins(
            selectedBoard,
            component
        )

        if not recommendations:
            return

        lines = [
            f"Board: {selectedBoard.name}",
            f"Component: {component.name}",
            "",
            "Recommended GPIO assignments:"
        ]

        for connection in component.pins:
            if connection.pinId in recommendations:
                lines.append(
                    f"{connection.name}: "
                    f"{recommendations[connection.pinId]}"
                )

        warnings = []

        for connection in component.pins:
            warnings.extend(
                getElectricalWarnings(
                    selectedBoard,
                    component,
                    connection
                )
            )

        if warnings:
            lines.append("")
            lines.append("KNOWN ELECTRICAL WARNINGS:")

            for warning in dict.fromkeys(warnings):
                lines.append(warning)

        lines.append("")
        lines.append(
            "Note: GPIO recommendations are logical only "
            "Electrical safety has not been fully verified"
        )

        QApplication.clipboard().setText(
            "\n".join(lines)
        )

        copyPinsButton.setText("copied!")

    copyPinsButton.clicked.connect(copyPinMapping)

    def savePinMapping():
        if selectedBoard is None:
            return
        
        recommendations = recommendComponentPins(
            selectedBoard,
            component
        )

        if recommendations is None:
            return

        warnings = summarizeComponentCompatibility(
            selectedBoard,
            component
        )["warnings"]

        exportData = {
            "board": {
                "id": selectedBoard.boardId,
                "name": selectedBoard.name
            },
            "component": {
                "id": component.componentId,
                "name": component.name
            },
            "pinAssignments": recommendations,
            "electricalWarnings": list(
                dict.fromkeys(warnings)
            ),
            "electricalSafetyVerified": False
        }

        filePath, _ = QFileDialog.getSaveFileName(
            dialog,
            "Save Pin Mapping",
            f"{component.componentId}_pin_mapping.json",
            "JSON Files (*.json)"
        )

        if not filePath:
            return

        try:
            with open(filePath, "w", encoding = "utf-8") as file:
                json.dump(exportData, file, indent = 4)

        except OSError as error:
            QMessageBox.warning(
                dialog,
                "Export Failed",
                str(error)
            )
            return
        
        QMessageBox.information(
            dialog, 
            "Export Complete",
            "Pin mapping saved successfully"
        )

    savePinsButton = QPushButton("Save Pin Mapping")
    savePinsButton.clicked.connect(savePinMapping)

    savePinsButton.setEnabled(
        selectedBoard is not None
    )

    formLayout.addRow("", savePinsButton)

    copyPinsButton.setEnabled(selectedBoard is not None)

    formLayout.addRow("", copyPinsButton)

    connectionTable = QTableWidget()
    connectionTable.setColumnCount(4)

    connectionTable.setHorizontalHeaderLabels([
        "Pin",
        "Function",
        "Capability",
        "Direction"
    ])

    connectionTable.setRowCount(len(component.pins))

    connectionTable.verticalHeader().setVisible(False)

    connectionTable.setMinimumHeight(
        connectionTable.horizontalHeader().height()
        + connectionTable.verticalHeader().defaultSectionSize()
        * len(component.pins)
        + 8
    )

    for row, pin in enumerate(component.pins):
        connectionTable.setItem(
            row, 0, QTableWidgetItem(pin.name)
        )
        connectionTable.setItem(
            row, 1, QTableWidgetItem(pin.function)
        )
        connectionTable.setItem(
            row, 2, QTableWidgetItem(pin.requiredCapability)
        )
        connectionTable.setItem(
            row, 3, QTableWidgetItem(pin.direction)
        )
    
    connectionTable.horizontalHeader().setStretchLastSection(True)

    connectionTable.horizontalHeader().setSectionResizeMode(
        QHeaderView.ResizeMode.Stretch
    )
    
    connectionTable.setEditTriggers(
        QTableWidget.EditTrigger.NoEditTriggers
    )

    connectionDetails = QLabel("Sekect a connection to view details")
    connectionDetails.setWordWrap(True)

    def showConnectionDetails(row, column):
        pin = component.pins[row]

        connectionDetails.setText(
            f"Pin: {pin.name}\n"
            f"Function: {pin.function}\n"
            f"Capability: {pin.requiredCapability}\n"
            f"Direction: {pin.direction}\n"
            f"Notes: {pin.notes or 'No additional notes'}"
        )

        board = selectedBoard

        electricalWarningLabel.clear()
        electricalWarningLabel.hide()

        if board is not None:
            warnings = getElectricalWarnings(
                board, component, pin
            )

            if warnings:
                electricalWarningLabel.setText("\n\n".join(warnings))
                electricalWarningLabel.show()

        if board is None:
            candidatePinsLabel.setText("Candidate board pins: Select a board first")
            return

        if pin.requiredCapability in ("power", "ground", "none"):
            candidatePinsLabel.setText(
                "Candidate board pins: Power, ground and NC connections "
                "are not handled by GPIO matching"
            )
            return
        
        candidates = findPinsForComponentConnection(board, pin)

        if candidates:
            pinNames = ", ".join(candidate.name for candidate in candidates)
            candidatePinsLabel.setText(
                f"Logical GPIO candidates: {pinNames}\n"
                "Electrical compatibility has not been verified"
            )
        else:
            candidatePinsLabel.setText("No GPIO candidates found for this connection")
    
    connectionTable.cellClicked.connect(showConnectionDetails)

    contentLayout.addWidget(connectionTable)

    contentLayout.addWidget(connectionDetails)

    candidatePinsLabel = QLabel("Candidate board pins: Select a connection")
    candidatePinsLabel.setWordWrap(True)

    contentLayout.addWidget(candidatePinsLabel)

    electricalWarningLabel = QLabel("")
    electricalWarningLabel.setWordWrap(True)
    electricalWarningLabel.hide()
    electricalWarningLabel.setStyleSheet("""
        QLabel {
            color: #FFB4AB;
            background-color: #3A2024;
            border: 1px solid #8B454D;
            border-radius: 6px;
            padding: 10px;
            font-weight: bold;
        }
    """)

    contentLayout.addWidget(
        createSectionHeader("ELECTRICAL SAFETY")
    )

    contentLayout.addWidget(electricalWarningLabel)

    closeButton = QPushButton("close")
    closeButton.clicked.connect(dialog.accept)

    dialogLayout.addWidget(closeButton)

    dialog.exec()