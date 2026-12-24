import csv

def recordTelemetry(records, timestamp, currentSample, numericFields):
    if not numericFields:
        return

    record = {
        "timestamp": timestamp,
        "elapsed": currentSample
    }

    for sensorName, value in numericFields.items():
        record[f"sensor:{sensorName}"] = value
    
    records.append(record)

def getTelemetryColumns(records):
    fieldnames = ["timestamp", "elapsed"]

    for record in records:
        for key in record:
            if key not in fieldnames:
                fieldnames.append(key)
    
    return fieldnames

def writeTelemetryCSV(filePath, records):
    fieldnames = getTelemetryColumns(records)

    with open(filePath, "w", newline = "", encoding = "utf-8-sig") as file:
        writer = csv.DictWriter(
            file,
            fieldnames = fieldnames
        )

        writer.writeheader()
        writer.writerows(records)