import json
import random

def generateSampleMessage(profile = "Environmental"):
    # environment
    if profile == "Environmental":
        data = {
            "temperature": round(random.uniform(25, 35), 1),
            "humidity": random.randint(50, 80),
            "pressure": round(random.uniform(990, 1030), 1)
        }
    # electrical
    elif profile == "Electrical":
        voltage = round(random.uniform(3.0 ,3.3), 2)
        current = round(random.uniform(0.1, 0.5), 2)

        data = {
            "voltage": voltage,
            "current": current,
            "power": round(voltage * current, 2)
        }
    # distance
    elif profile == "Distance":
        data = {
            "distance": round(random.uniform(2, 400), 1)
        }
    # motion
    elif profile == "Motion":
        data = {
            "acceleration_X": round(random.uniform(-2, 2), 2),
            "acceleration_y": round(random.uniform(-2, 2), 2),
            "acceleration_z": round(random.uniform(-2, 2), 2),
        }
    # light
    elif profile == "Light":
        data = {
            "light_intensity": random.randint(0, 1000)
        }
    
    else:
        raise ValueError(f"unknown profile: {profile}")
    
    data["status"] = "OK"

    return json.dumps(data)