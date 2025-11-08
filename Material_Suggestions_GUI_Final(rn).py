import tkinter as tk
from tkinter import ttk, messagebox
import pandas as pd
import numpy as np
import os

# ===================================================
# 1️⃣ Load or create dataset
# ===================================================
csv_path = "materials2.csv"

if not os.path.exists(csv_path):
    data = {
        "name": ["Steel", "Stainless Steel", "Aluminum", "Copper", "Titanium", "Magnesium",
                 "Brass", "Cast Iron", "Concrete", "Glass", "Wood", "Polyethylene",
                 "Polypropylene", "Epoxy Resin", "Nylon", "Carbon Fiber Composite",
                 "Kevlar Composite", "Ceramic (Alumina)", "Glass Fiber Composite", "Recycled Aluminum"],
        "density": [7850, 8000, 2700, 8960, 4500, 1740, 8500, 7200, 2400, 2500, 600, 950, 900, 1200, 1150, 1600, 1440, 3900, 1900, 2700],
        "yield_strength": [350, 250, 200, 70, 830, 160, 250, 200, 3, 70, 40, 30, 35, 65, 80, 600, 360, 300, 450, 190],
        "modulus": [210, 200, 69, 110, 116, 45, 100, 170, 25, 70, 12, 1, 1.5, 3.5, 2.5, 150, 83, 370, 70, 68],
        "carbon_footprint": [8.0, 6.2, 6.0, 4.0, 9.5, 13.0, 5.0, 3.5, 1.5, 2.5, 0.8, 2.1, 1.8, 3.0, 3.5, 20.0, 18.0, 2.2, 15.0, 2.0]
    }
    df = pd.DataFrame(data)
    df.to_csv(csv_path, index=False)
else:
    df = pd.read_csv(csv_path)

# ===================================================
# 2️⃣ Parameters
# ===================================================
weights_mech = {"density": 0.3, "yield_strength": 0.5, "modulus": 0.2}
weight_mech_vs_co2 = (0.6, 0.4)
tolerance = {"density": 0.0666, "yield_strength": 0.04, "modulus": 0.1}

# ===================================================
# 3️⃣ Core logic
# ===================================================
def relative_diff(a, b):
    return abs(a - b) / max(a, 1e-9)

def mechanical_distance(base, candidate):
    diffs = {p: relative_diff(base[p], candidate[p]) for p in weights_mech}
    D_mech = sum(weights_mech[p] * diffs[p] for p in weights_mech)
    return D_mech, diffs

def total_distance(base, candidate):
    D_mech, diffs = mechanical_distance(base, candidate)
    D_co2 = relative_diff(base["carbon_footprint"], candidate["carbon_footprint"])
    total = weight_mech_vs_co2[0] * D_mech - weight_mech_vs_co2[1] * D_co2
    return total, D_mech, D_co2, diffs

def find_best_substitute(base_name):
    base = df[df["name"] == base_name].iloc[0]
    best_candidate = None
    best_score = np.inf

    for _, cand in df.iterrows():
        if cand["name"] == base_name:
            continue

        total, D_mech, D_co2, diffs = total_distance(base, cand)
        within_tol = all(diffs[p] <= tolerance[p] for p in tolerance)

        if within_tol and cand["carbon_footprint"] < base["carbon_footprint"]:
            if total < best_score:
                best_score = total

                # Compute both absolute and relative differences
                diff_density_abs = abs(base["density"] - cand["density"])
                diff_ys_abs = abs(base["yield_strength"] - cand["yield_strength"])
                diff_mod_abs = abs(base["modulus"] - cand["modulus"])
                diff_co2_abs = abs(base["carbon_footprint"] - cand["carbon_footprint"])

                best_candidate = {
                    "Base Material": base_name,
                    "Substitute": cand["name"],
                    "Base Density (kg/m³)": base["density"],
                    "Sub Density (kg/m³)": cand["density"],
                    "ΔDensity [kg/m³] (%)": f"{diff_density_abs:.0f} ({diffs['density']*100:.1f}%)",
                    "Base Yield Strength (MPa)": base["yield_strength"],
                    "Sub Yield Strength (MPa)": cand["yield_strength"],
                    "ΔYield Strength [MPa] (%)": f"{diff_ys_abs:.0f} ({diffs['yield_strength']*100:.1f}%)",
                    "Base Elasticity (GPa)": base["modulus"],
                    "Sub Elasticity (GPa)": cand["modulus"],
                    "ΔElasticity [GPa] (%)": f"{diff_mod_abs:.1f} ({diffs['modulus']*100:.1f}%)",
                    "Base CO₂ (kg CO₂/kg)": base["carbon_footprint"],
                    "Sub CO₂ (kg CO₂/kg)": cand["carbon_footprint"],
                    "CO₂ Difference [kg CO₂/kg] (%)": f"{diff_co2_abs:.2f} ({D_co2*100:.1f}%)",
                    "Mechanical Score": round(D_mech, 4),
                    "Total Score": round(total, 4)
                }

    return best_candidate

# ===================================================
# 4️⃣ GUI setup
# ===================================================
root = tk.Tk()
root.title("Material Substitution Finder")
root.geometry("800x600")
root.resizable(False, False)

style = ttk.Style()
style.configure("TButton", font=("Segoe UI", 11))
style.configure("TLabel", font=("Segoe UI", 12))
style.configure("TCombobox", font=("Segoe UI", 11))

# Title
ttk.Label(root, text="🔍 Material Substitution Finder", font=("Segoe UI", 16, "bold")).pack(pady=15)

# Dropdown menu
ttk.Label(root, text="Select Base Material:").pack(pady=5)
selected_material = tk.StringVar()
material_combo = ttk.Combobox(root, textvariable=selected_material, state="readonly", width=40)
material_combo["values"] = df["name"].tolist()
material_combo.pack(pady=5)

# Output box
output_box = tk.Text(root, height=20, width=100, font=("Consolas", 10))
output_box.pack(pady=10)

# ===================================================
# 5️⃣ Button logic
# ===================================================
def on_find_substitute():
    output_box.delete("1.0", tk.END)
    material = selected_material.get()

    if not material:
        messagebox.showwarning("Warning", "Please select a base material.")
        return

    result = find_best_substitute(material)

    if result:
        output_box.insert(tk.END, f"✅ Best substitution for {material}:\n\n")

        # Display both materials' data
        output_box.insert(tk.END, f"Base Material: {result['Base Material']}\n")
        output_box.insert(tk.END, f"  Density: {result['Base Density (kg/m³)']} kg/m³\n")
        output_box.insert(tk.END, f"  Yield Strength: {result['Base Yield Strength (MPa)']} MPa\n")
        output_box.insert(tk.END, f"  Elasticity (Modulus): {result['Base Elasticity (GPa)']} GPa\n")
        output_box.insert(tk.END, f"  Carbon Footprint: {result['Base CO₂ (kg CO₂/kg)']} kg CO₂/kg\n\n")

        output_box.insert(tk.END, f"Substitute: {result['Substitute']}\n")
        output_box.insert(tk.END, f"  Density: {result['Sub Density (kg/m³)']} kg/m³\n")
        output_box.insert(tk.END, f"  Yield Strength: {result['Sub Yield Strength (MPa)']} MPa\n")
        output_box.insert(tk.END, f"  Elasticity (Modulus): {result['Sub Elasticity (GPa)']} GPa\n")
        output_box.insert(tk.END, f"  Carbon Footprint: {result['Sub CO₂ (kg CO₂/kg)']} kg CO₂/kg\n\n")

        # Comparison
        output_box.insert(tk.END, f"ΔDensity [kg/m³] (%): {result['ΔDensity [kg/m³] (%)']}\n")
        output_box.insert(tk.END, f"ΔYield Strength [MPa] (%): {result['ΔYield Strength [MPa] (%)']}\n")
        output_box.insert(tk.END, f"ΔElasticity [GPa] (%): {result['ΔElasticity [GPa] (%)']}\n")
        output_box.insert(tk.END, f"CO₂ Difference [kg CO₂/kg] (%): {result['CO₂ Difference [kg CO₂/kg] (%)']}\n")
        output_box.insert(tk.END, f"Mechanical Score: {result['Mechanical Score']}\n")
        output_box.insert(tk.END, f"Total Score: {result['Total Score']}\n")

        # Save full data to CSV
        output_file = f"best_substitution_for_{material}.csv"
        pd.DataFrame([result]).to_csv(output_file, index=False)
        output_box.insert(tk.END, f"\n💾 Saved result to {output_file}")

    else:
        output_box.insert(tk.END, f"❌ No fit substitution found for {material}")

# ===================================================
# 6️⃣ Buttons
# ===================================================
button_frame = ttk.Frame(root)
button_frame.pack(pady=10)

ttk.Button(button_frame, text="Find Substitute", command=on_find_substitute).grid(row=0, column=0, padx=10)
ttk.Button(button_frame, text="Exit", command=root.destroy).grid(row=0, column=1, padx=10)

# ===================================================
# 7️⃣ Run GUI
# ===================================================
root.mainloop()

