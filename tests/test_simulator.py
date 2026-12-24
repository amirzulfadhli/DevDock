import unittest
import json

from devdock.simulator import generateSampleMessage

class TestSimulator(unittest.TestCase):

    # profile
    ## environmental
    def test_environmental_profile(self):
        data = json.loads(generateSampleMessage("Environmental"))

        self.assertEqual(data["status"], "OK")
        self.assertTrue(25 <= data["temperature"] <= 35)
        self.assertTrue(50 <= data["humidity"] <= 80)
        self.assertTrue(990 <= data["pressure"] <= 1030)

    ## electrical
    def test_electrical_profile(self):
        data = json.loads(generateSampleMessage("Electrical"))

        self.assertTrue(3.0 <= data["voltage"] <= 3.3)
        self.assertTrue(0.1 <= data["current"] <= 0.5)

        power = round(data["voltage"] * data["current"], 2)

        self.assertEqual(data["power"], power)

    ## distance
    def test_distance_profile(self):
        data = json.loads(generateSampleMessage("Distance"))

        self.assertTrue(2 <= data["distance"] <= 400)

    ## motion
    def test_motion_profile(self):
        data = json.loads(generateSampleMessage("Motion"))

        self.assertTrue(-2 <= data["acceleration_x"] <= 2)
        self.assertTrue(-2 <= data["acceleration_y"] <= 2)
        self.assertTrue(-2 <= data["acceleration_z"] <= 2)

    ## light
    def test_light_profile(self):
        data = json.loads(generateSampleMessage("Light"))

        self.assertTrue(0 <= data["light_intensity"] <= 1000)

    ## invalid
    def test_invalid_profile(self):
        with self.assertRaises(ValueError):
            generateSampleMessage("Unknown")

if __name__ == "__main__":
    unittest.main()