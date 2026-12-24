from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QFormLayout,
    QLabel,
    QComboBox,
    QTableWidget,
    QTableWidgetItem,
    QAbstractItemView,
    QPushButton
)

def showBoardInfo(parent, board):
    if board is None:
        return

    dialog = QDialog(parent)
    dialog.setWindowTitle("Board Specifications")
    dialog.setMinimumHeight(400)
    dialog.resize(750, 550)

    dialogLayout = QVBoxLayout(dialog)
    formLayout = QFormLayout()

    formLayout.addRow("Board:", QLabel(board.name))
    formLayout.addRow("Board ID:", QLabel(board.boardId))
    formLayout.addRow("Manufacturer:", QLabel(board.manufacturer))
    formLayout.addRow("Microcontroller:", QLabel(board.microcontroller))
    formLayout.addRow("Architecture:", QLabel(board.architecture))
    formLayout.addRow("Logic Voltage:", QLabel(f"{board.logicVoltage} V"))
    formLayout.addRow("Catalogued Pins:", QLabel(str(len(board.pins))))

    featuresLabel = QLabel(", ".join(board.features))
    featuresLabel.setWordWrap(True)

    formLayout.addRow("Features:", featuresLabel)

    dialogLayout.addLayout(formLayout)

    capabilityFilter = QComboBox()

    capabilityFilter.addItem("All pins", "all")

    for capability in [
        "digital", "adc", "dac", "pwm", "i2c", "spi", "uart", "power", "ground"
    ]:

        capabilityFilter.addItem(
            capability.upper(),
            capability
        )
    
    dialogLayout.addWidget(QLabel("Filter by capability:"))
    dialogLayout.addWidget(capabilityFilter)

    pinTable = QTableWidget()

    pinTable.setColumnCount(3)
    pinTable.setHorizontalHeaderLabels([
        "Pin",
        "Capabilities",
        "Restriction"
    ])

    pinTable.setRowCount(len(board.pins))

    pinTable.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)

    for row, pin in enumerate(board.pins):
        pinTable.setItem(row, 0, QTableWidgetItem(pin.name))

        pinTable.setItem(row, 1, QTableWidgetItem(", ".join(pin.capabilities)))

        if pin.reserved:
            restriction = "Reserved"
        elif pin.inputOnly:
            restriction = "Input only"
        else:
            restriction = "None"

        pinTable.setItem(row, 2, QTableWidgetItem(restriction))

    def filterPins():
        selectedCapability = capabilityFilter.currentData()

        for row, pin in enumerate(board.pins):
            matches = (
                selectedCapability == "all"
                or selectedCapability in pin.capabilities
            )

            pinTable.setRowHidden(row, not matches)
    
    def showPinDetails():
        row = pinTable.currentRow()

        if row < 0:
            pinDetailsLabel.setText("select a pin to view details")
            return
        
        pin = board.pins[row]

        gpioNumber = (
            str(pin.gpioNumber)
            if pin.gpioNumber is not None
            else "N/A"
        )

        restriction = (
            "Reserved" if pin.reserved
            else "Input only" if pin.inputOnly
            else "None recorded"
        )

        details = (
            f"Pin : {pin.name}\n"
            f"GPIO Number: {gpioNumber}\n"
            f"Capabilities: {', '.join(pin.capabilities)}\n"
            f"Restriction: {restriction}\n"
            f"Notes: {pin.notes or 'No additional notes'}"
        )

        pinDetailsLabel.setText(details)

    pinTable.itemSelectionChanged.connect(showPinDetails)

    capabilityFilter.currentIndexChanged.connect(filterPins)

    pinTable.horizontalHeader().setStretchLastSection(True)

    dialogLayout.addWidget(QLabel("Pin Capabilities"))
    dialogLayout.addWidget(pinTable)

    pinDetailsLabel = QLabel("Select a pin to view details")
    pinDetailsLabel.setWordWrap(True)

    dialogLayout.addWidget(pinDetailsLabel)

    closeButton = QPushButton("Close")
    closeButton.clicked.connect(dialog.accept)

    dialogLayout.addWidget(closeButton)

    dialog.exec()
