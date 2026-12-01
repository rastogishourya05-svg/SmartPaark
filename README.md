# SmartPark AI — Intelligent Parking Allocation Agent

A local Streamlit simulation for a B.Tech AI viva. Four zones each contain two car bays, two bike bays and one EV charging bay. Six sample vehicles arrive through the same agent used by the entry button. A fresh session starts with 14 free bays.

## Run locally

From the project folder on Windows, use Python 3.13 to create and activate an environment. If the project already has a prepared `.venv`, skip directly to activation and launch.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

On macOS or Linux, create the environment with `python3.13 -m venv .venv` and activate with `source .venv/bin/activate`. Open the local address printed by Streamlit. Once dependencies are installed, the demonstration runs offline.

## Explain the agent

1. **Perceive.** Read the arriving vehicle type, bay types, occupancy, walking distances and hourly rates.
2. **Apply constraints.** The goal is to park the arrival in an available, type-compatible bay. In this model each bay serves exactly one vehicle class, and EVs require a charger.
3. **Score feasible actions.** Convert distance and rate into suitability with `(maximum − value) / (maximum − minimum)`, using only the current candidates. Equal values receive 1. Congestion suitability is the fraction of all bays in that zone free before allocation.
4. **Choose and act.** With default preferences, utility is `0.50 × distance suitability + 0.30 × cost suitability + 0.20 × congestion suitability`. Highest utility wins. Ties use ascending bay ID. Sliders are relative weights divided by their sum. At least one must be positive.
5. **Update.** Mark the winner occupied and save the pre-allocation comparison. If the candidate set is empty, queue the arrival. An exit triggers a fresh evaluation with current preferences for the oldest compatible waiting vehicle.

For example, suitability values of 1.0 for distance, 0.5 for cost and 0.8 for congestion produce a utility of **0.81**. Scores describe the choices at that moment. A later arrival can see different candidates and congestion levels.

## Three-minute walkthrough

1. Reset and point out the latest allocation in blue. Read its explanation and compare its utility with the other feasible bays.
2. Select EV. Set distance to 100 and both other weights to zero, then simulate entry. Note the winning distance. Reset and repeat with cost alone to show how the same starting state produces a different choice.
3. Reset again. Select EV and simulate four EV entries. The first three take the remaining chargers. The fourth waits even though ordinary bays remain free.
4. Select an occupied EV bay for exit. The waiting EV immediately takes it. Open **Queue & history** to show the exit and allocation, then **Zone occupancy** to inspect the distribution.

## Code guide

| File | Responsibility |
| --- | --- |
| `parking_agent.py` | Filter and rank candidate slots without changing them |
| `parking_environment.py` | Construct the world, apply decisions and manage arrivals, departures and queue order |
| `app.py` | Store one environment per Streamlit session and render controls, map and decision evidence |
| `tests/test_agent.py` | Check preferences, hard constraints, utility calculations, ties and queue handling |

Run the tests with `python -m unittest discover -s tests -v`. Each browser session has its own in-memory world. Reset restores sample data and default weights. Congestion is estimated from occupancy, and hourly rates are fixed sample values. The agent uses an explicit decision rule and requires no training.
# SmartPaark
