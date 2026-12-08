import numpy as np
import requests
import pandas as pd
from Data_Analyse_Vraag import Demand

class DataPreProcessing:
    def __init__(self, bike_type, gekozen_depot):
        self.demand = Demand()
        self.bike_type = bike_type
        self.gekozen_depot = gekozen_depot
        
        self.winkels = {
            "Rotterdam": (51.9225, 4.479167),
            "Leiden": (52.158333, 4.493056),
            "Den Haag": (52.0705, 4.3007),
            "Delft": (52.006667, 4.355556),
            "Breda": (51.5888, 4.7760),
            "Utrecht": (52.0907, 5.1214),
            "Amsterdam": (52.3676, 4.9541),
        }

        self.depots = {
            "Haarlem WH": (52.3874, 4.6462),
            "Den Hoorn WH": (52.0033, 4.3181),
            "Utrecht WH": (52.0907, 5.1214),
            "Amsterdam WH": (52.3676, 4.9041),
        }
        
        self.winkel_locaties = list(self.winkels.keys())
        self.winkel_coordinaten = np.array(list(self.winkels.values()))  
        self.depot_coordinaten = np.array([self.depots[self.gekozen_depot]])
        self.coordinaten_matrix = np.concatenate((self.depot_coordinaten, self.winkel_coordinaten), axis=0)
        
    def demand_dict_to_df(self, input_dict, winkel_locatie):
        df = pd.DataFrame({winkel_locatie: list(input_dict.values())},
                          index = input_dict.keys())
        return df

    def return_demand_df(self):
        demand_0 = self.demand.return_dict_info(self.winkel_locaties[0], self.bike_type)
        demand_df = self.demand_dict_to_df(demand_0, self.winkel_locaties[0])

        for winkel in range(1, len(self.winkel_locaties)):
            demand_i = self.demand.return_dict_info(self.winkel_locaties[winkel], self.bike_type)
            sub_df = self.demand_dict_to_df(demand_i, self.winkel_locaties[winkel])
            demand_df = pd.concat([demand_df, sub_df], axis=1)

        return demand_df

    def return_demand_for_selected_month(self, month_index):
        demand_df = self.return_demand_df()
        return np.array([0] + list(demand_df.iloc[month_index])) # 0 is het depot

    def return_kosten_matrix(self, profiel="driving"):
        punten = self.coordinaten_matrix
        coords = ";".join(f"{lon},{lat}" for lat, lon in punten)
        url = f"http://router.project-osrm.org/table/v1/{profiel}/{coords}"
        params = {"annotations": "distance,duration"}
        response = requests.get(url, params=params, timeout=30)
        data = response.json()
    
        if data["code"] != "Ok":
            raise Exception(f"Matrix niet gevonden: {data}")
    
        afstanden_km = [[d / 1000 if d is not None else None for d in rij]
                        for rij in data["distances"]]
        afstand_km_dp = np.array(afstanden_km) * 0.81 #km afstand * dieselprijs/km (0.81)
        tijden_min = [[t / 60 if t is not None else None for t in rij]
                      for rij in data["durations"]]
        
        tijden_uur = np.array(tijden_min) / 60  #tijd in minuten/60 is in uur
        tijden_uur_ul = tijden_uur * 20  #tijd in uur * uurloon (20)
        complete_matrix = afstand_km_dp + tijden_uur_ul

        return complete_matrix

    def return_kosten_df(self):
        distance_arr = np.array(self.return_kosten_matrix())
        df = pd.DataFrame(np.round(distance_arr, 2))
        alle_locaties = [self.gekozen_depot]+self.winkel_locaties
        df.columns = alle_locaties
        indices_names = {index: alle_locaties[index] for index in range(len(alle_locaties))}
        df = df.rename(index=indices_names)
        return df