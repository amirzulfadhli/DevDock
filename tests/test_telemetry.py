import unittest

from devdock.telemetry import processMessage, extractNumericFields, updateSensorHistories

class TextTelemetry(unittest.TestCase):

    # valid json
    def test_valid_json(self):
        messageType, data = processMessage('{"voltage": 3.3}')


        self.assertEqual(messageType, "JSON")
        self.assertEqual(data, {"voltage": 3.3})

    # plain text
    def test_plain_text(self):
        messageType, data = processMessage("Hello")

        self.assertEqual(messageType, "TEXT")
        self.assertIsNone(data)

    # invalid json
    def test_invalid_json(self):
        messageType, data = processMessage('{"voltage": 3.3')

        self.assertEqual(messageType, "INVALID JSON")
        self.assertIsNone(data)
    
    # extract numeric fields
    def test_extract_numeric_fields(self):
        data = {
            "voltage": 3.3,
            "distance": 25,
            "status": "OK",
            "active": True
        }

        result = extractNumericFields(data)

        self.assertEqual(result, {
            "voltage": 3.3,
            "distance": 25
        })

    # invalid numeric values
    def test_invalid_numeric_values(self):
        data = {
            "voltage": 3.3,
            "invalid": float("nan"),
            "positive": float("inf"),
            "negative": float("-inf")
        }

        result = extractNumericFields(data)

        self.assertEqual(result, {"voltage": 3.3,})

    # non dictionary data
    def test_non_dictionary_data(self):
        self.assertEqual(extractNumericFields([1, 2, 3]), {})
        self.assertEqual(extractNumericFields(None), {})

    # negative and zero values
    def test_negative_and_zero_values(self):
        data = {
            "acceleration_x": -1.5,
            "current": 0
        }

        self.assertEqual(extractNumericFields(data), data)
        
if __name__ == "__main__":
    unittest.main()