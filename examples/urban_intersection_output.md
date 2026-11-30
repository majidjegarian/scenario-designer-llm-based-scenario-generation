**Abstract Scenario [1]**

Part I:

In a busy urban intersection, a pedestrian steps off the curb, attempting to cross the road while the ego vehicle approaches at moderate speed. The driver must decide whether to slow down or yield to the pedestrian. Weather conditions are clear, with moderate visibility and normal traffic density.

Part II:

```json
{
  "Environment": "Urban",
  "Road Type": "Intersection",
  "Ego Vehicle": "Ego vehicle",
  "Entities": ["pedestrian"],
  "Relationships": ["pedestrian-to-ego-vehicle"],
  "Maneuvers": ["braking", "yielding"],
  "Speed of ego": "Medium",
  "Weather condition": "Clear",
  "Time of the day": "Daytime",
  "Visibility": "Moderate",
  "Traffic density": "Medium",
  "Goal of the Scenario": "Emergency braking performance"
}
```

**Abstract Scenario [2]**

Part I:

A vehicle turns left at a busy intersection, approaching a pedestrian who is stepping off the curb. The ego vehicle must decide whether to stop or slow down to avoid the pedestrian. Weather conditions are overcast, with low visibility and high traffic density.

Part II:

```json
{
  "Environment": "Urban",
  "Road Type": "Intersection",
  "Ego Vehicle": "Turning vehicle",
  "Entities": ["pedestrian"],
  "Relationships": ["pedestrian-to-ego-vehicle"],
  "Maneuvers": ["slowing down", "stopping"],
  "Speed of ego": "Fast",
  "Weather condition": "Overcast",
  "Time of the day": "Daytime",
  "Visibility": "Low",
  "Traffic density": "High",
  "Goal of the Scenario": "Pedestrian safety"
}
```

**Abstract Scenario [3]**

Part I:

At a quiet urban street, a pedestrian suddenly steps out onto the road as the ego vehicle approaches at a low speed. The driver must decide whether to stop or yield to the pedestrian. Weather conditions are clear, with high visibility and low traffic density.

Part II:

```json
{
  "Environment": "Urban",
  "Road Type": "Straight road",
  "Ego Vehicle": "Ego vehicle",
  "Entities": ["pedestrian"],
  "Relationships": ["pedestrian-to-ego-vehicle"],
  "Maneuvers": ["braking", "yielding"],
  "Speed of ego": "Slow",
  "Weather condition": "Clear",
  "Time of the day": "Daytime",
  "Visibility": "High",
  "Traffic density": "Low",
  "Goal of the Scenario": "Emergency stopping performance"
}
```
