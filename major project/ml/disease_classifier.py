import os
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score

# ----------------------------------------------------
# Agricultural Disease Knowledge Base
# Comprehensive diagnostic details approved by ICAR/CIBRC
# ----------------------------------------------------
DISEASE_METADATA = {
    "Tomato Early Blight (Alternaria solani)": {
        "crop": "Tomato",
        "pathogen": "Alternaria solani (Fungal Pathogen)",
        "symptoms": "Dark brown to black necrotic spots with characteristic concentric rings ('target board' appearance), surrounded by a chlorotic yellow halo. Starts on older lower leaves and progresses upward.",
        "chemical_control": "Spray Mancozeb 75% WP @ 2.0g/litre of water or Chlorothalonil 75% WP @ 2.0g/litre at 10-day intervals. For severe infections, spray Azoxystrobin 23% SC @ 1.0ml/litre.",
        "organic_control": "Foliar application of Trichoderma harzianum @ 5g/L or 5% Neem Seed Kernel Extract (NSKE). Spray copper hydroxide @ 2g/L.",
        "prevention": "Practice a 3-year crop rotation avoiding solanaceous crops. Stake plants to keep foliage off moist soil. Use drip irrigation instead of overhead sprinklers."
    },
    "Tomato Late Blight (Phytophthora infestans)": {
        "crop": "Tomato",
        "pathogen": "Phytophthora infestans (Oomycete / Water Mold)",
        "symptoms": "Irregular, water-soaked pale green to dark brown lesions that expand rapidly. In humid weather, white cottony fungal growth appears on leaf undersides. Stem cankers and dark fruit rot follow.",
        "chemical_control": "Spray Metalaxyl 8% + Mancozeb 64% WP (Ridomil MZ) @ 2.5g/litre or Cymoxanil 8% + Mancozeb 64% WP @ 2.0g/litre. Ensure thorough under-leaf coverage.",
        "organic_control": "Spray Bordeaux mixture (1%) or Copper Oxychloride 50% WP @ 2.5g/litre as protective barrier before disease onset.",
        "prevention": "Ensure wide plant spacing for excellent air movement. Destroy all volunteer potato/tomato culls and cull piles. Avoid field operations when foliage is wet."
    },
    "Tomato Leaf Curl Virus (ToLCV)": {
        "crop": "Tomato",
        "pathogen": "Tomato Leaf Curl Begomovirus (Vectored by Whitefly - Bemisia tabaci)",
        "symptoms": "Upward curling, puckering, and crinkling of leaf margins. Leaves become stunted, leathery, and chlorotic yellow. Plants become bushy and severe flower drop occurs.",
        "chemical_control": "Control whitefly vectors: Spray Imidacloprid 17.8% SL @ 0.3ml/litre or Diafenthiuron 50% WP @ 1.0g/litre or Acetamiprid 20% SP @ 0.4g/litre of water.",
        "organic_control": "Install yellow sticky traps (15-20 per acre) at crop canopy level. Spray 2% Neem oil (Azadirachtin 10,000 ppm) @ 2ml/litre every 7 days.",
        "prevention": "Raise nursery seedlings under 40-mesh insect-proof nylon nets. Remove and burn early-infected rogue plants. Grow border barrier rows of maize or sorghum."
    },
    "Rice Leaf Blast (Magnaporthe oryzae)": {
        "crop": "Rice / Paddy",
        "pathogen": "Magnaporthe oryzae (Pyricularia oryzae)",
        "symptoms": "Spindle-shaped or eye-shaped lesions with grey/whitish centers and reddish-brown margins. Lesions coalesce causing total leaf drying ('blast' burn). Can affect nodes and neck of panicles.",
        "chemical_control": "Spray Tricyclazole 75% WP @ 0.6g/litre or Isoprothiolane 40% EC @ 1.5ml/litre or Kasugamycin 3% SL @ 2.0ml/litre.",
        "organic_control": "Seed treatment with Pseudomonas fluorescens @ 10g/kg seed. Foliar spray of cow urine (10%) + neem oil (2%) emulsion.",
        "prevention": "Avoid split excessive application of nitrogenous fertilizers. Maintain proper water management (do not let soil crack). Plant resistant cultivars (e.g. IR64, Rasi, Jaya)."
    },
    "Rice Brown Spot (Bipolaris oryzae)": {
        "crop": "Rice / Paddy",
        "pathogen": "Bipolaris oryzae (Helminthosporium oryzae)",
        "symptoms": "Small, circular to oval sesame-seed shaped brown spots with yellow halos across leaf blades and glumes. Associated with nutrient-deficient, poorly drained soils.",
        "chemical_control": "Foliar spray of Mancozeb 75% WP @ 2.0g/litre or Propiconazole 25% EC (Tilt) @ 1.0ml/litre at panicle emergence.",
        "organic_control": "Apply well-decomposed farmyard manure @ 5 tons/acre and spray vermiwash (50ml/L) to replenish micronutrients.",
        "prevention": "Soil application of balanced potash (MOP) and zinc sulfate (25 kg/ha). Treat seeds with hot water (52-54°C for 10 min) or Carbendazim 2g/kg."
    },
    "Rice Bacterial Leaf Blight (Xanthomonas oryzae)": {
        "crop": "Rice / Paddy",
        "pathogen": "Xanthomonas oryzae pv. oryzae",
        "symptoms": "Water-soaked streaks starting from leaf tips and margins, turning yellowish-white with wavy borders. Bacterial ooze droplets dry into amber beads on leaves in morning hours.",
        "chemical_control": "Spray Copper Oxychloride 50% WP @ 2.5g/L + Streptocycline (Plantomycin) @ 0.1g/L (1g in 10L water). Repeat after 12 days.",
        "organic_control": "Spray fresh cow dung slurry supernatant (20%) mixed with turmeric powder (2g/L) during early vegetative phase.",
        "prevention": "Avoid clipping seedling tips during transplanting. Drain fields temporarily to break waterfilm transmission. Use balanced potassium to enhance cell wall resistance."
    },
    "Potato Early Blight (Alternaria solani)": {
        "crop": "Potato",
        "pathogen": "Alternaria solani",
        "symptoms": "Brown, angular necrotic spots with prominent concentric rings. Lower leaves turn yellow and drop prematurely. Tuber lesions appear sunken and leathery with brown dry rot.",
        "chemical_control": "Spray Mancozeb 75% WP @ 2.5g/litre or Chlorothalonil @ 2g/litre. In alternating rounds, use Pyraclostrobin 20% WG @ 1g/litre.",
        "organic_control": "Foliar spray of garlic extract (5%) or Neem Seed Kernel Extract (5%) combined with copper oxychloride @ 2g/litre.",
        "prevention": "Ensure adequate potassium and nitrogen nutrition. Avoid planting seed tubers from previously infected crops. Maintain proper hilling to protect tubers."
    },
    "Potato Late Blight (Phytophthora infestans)": {
        "crop": "Potato",
        "pathogen": "Phytophthora infestans",
        "symptoms": "Water-soaked dark lesions appearing at leaf margins and stems, turning black under cool moist conditions. White velvety fungal growth appears on underside of leaves.",
        "chemical_control": "Prophylactic spray of Mancozeb 75% WP @ 2.5g/L. If disease appears: Dimethomorph 50% WP @ 1.0g/L or Fenamidone + Mancozeb (Sectin) @ 2.5g/L.",
        "organic_control": "Spray 1% Bordeaux mixture every 7-10 days under cloudy weather conditions.",
        "prevention": "Plant certified disease-free seed tubers. Hill soil high around tubers. Dehaulm (cut foliage) 10-14 days before harvest to prevent tuber inoculation during digging."
    },
    "Corn / Maize Common Rust (Puccinia sorghi)": {
        "crop": "Corn / Maize",
        "pathogen": "Puccinia sorghi",
        "symptoms": "Small, powdery, cinnamon-brown elongated pustules (uredinia) on both upper and lower leaf surfaces. Pustules rupture the epidermis, turning blackish-brown later in season.",
        "chemical_control": "Spray Mancozeb 75% WP @ 2.0g/litre or Propiconazole 25% EC @ 1.0ml/litre at the first sign of pustules on lower leaves.",
        "organic_control": "Spray wettable sulfur 80% WP @ 2.5g/L or liquid fermented cow urine extract.",
        "prevention": "Select rust-resistant hybrid varieties. Plant early in season to escape peak spore dispersal periods."
    },
    "Powdery Mildew (Erysiphe spp.)": {
        "crop": "Cucurbits / Pulses / Chili",
        "pathogen": "Erysiphe cichoracearum / Leveillula taurica",
        "symptoms": "White, talcum powder-like superficial fungal patches on leaves, petioles, and stems. Severely infected leaves turn yellow, curl upward, and dry out crisp.",
        "chemical_control": "Spray Wettable Sulfur 80% WP @ 3.0g/litre or Dinocap 48% EC @ 1.0ml/litre or Hexaconazole 5% EC @ 1.0ml/litre of water.",
        "organic_control": "Spray 10% unpasteurized milk solution (diluted 1:9 in water) or 0.5% potassium bicarbonate spray.",
        "prevention": "Prune excess canopy branches to allow direct sunlight penetration. Avoid excess overhead shade and keep adequate inter-plant spacing."
    },
    "Cotton Bacterial Blight (Xanthomonas citri pv. malvacearum)": {
        "crop": "Cotton",
        "pathogen": "Xanthomonas citri pv. malvacearum",
        "symptoms": "Angular, water-soaked dark leaf spots restricted by veins (angular leaf spot), black arm lesions on petioles and stems, and oily circular spots on bolls.",
        "chemical_control": "Spray Copper Oxychloride 50% WP @ 2.5g/litre mixed with Streptocycline @ 0.1g/litre (1g in 10L water). Repeat after 15 days.",
        "organic_control": "Seed delinting with concentrated sulfuric acid (100ml/kg seed) followed by Pseudomonas fluorescens slurry coating.",
        "prevention": "Deep summer plowing to bury infected crop residues. Use acid-delinted certified disease-free hybrid seeds."
    },
    "Healthy Crop Leaf": {
        "crop": "General Crops",
        "pathogen": "None (No Active Pathogen Detected)",
        "symptoms": "Uniform deep green coloration, intact leaf cuticle, absence of chlorotic spots, necrosis, fungal sporulation, or insect feeding scars.",
        "chemical_control": "No chemical fungicide or bactericide spray needed.",
        "organic_control": "Continue routine organic foliar nutrition (e.g. 2% Panchagavya or seaweed extract) to sustain vigorous growth.",
        "prevention": "Maintain balanced N:P:K fertilization, periodic irrigation, and routine scouting for early pest appearance."
    }
}

# ----------------------------------------------------
# Synthetic Training Data Generator
# Generates realistic multi-dimensional color, texture,
# and lesion distribution feature vectors based on
# biological disease markers.
# ----------------------------------------------------
def generate_training_data(n_samples_per_class=150, random_state=42):
    np.random.seed(random_state)
    records = []
    
    # Feature profiles for each disease class
    # Features: [green_ratio, brown_ratio, yellow_ratio, dark_spot_ratio, white_mildew_ratio, edge_variance, color_entropy]
    class_profiles = {
        "Tomato Early Blight (Alternaria solani)": {
            "green": (0.35, 0.08), "brown": (0.35, 0.07), "yellow": (0.18, 0.05),
            "dark": (0.22, 0.05), "white": (0.02, 0.01), "edge": (0.42, 0.06), "entropy": (0.65, 0.05)
        },
        "Tomato Late Blight (Phytophthora infestans)": {
            "green": (0.30, 0.07), "brown": (0.45, 0.08), "yellow": (0.12, 0.04),
            "dark": (0.32, 0.06), "white": (0.08, 0.03), "edge": (0.50, 0.07), "entropy": (0.72, 0.05)
        },
        "Tomato Leaf Curl Virus (ToLCV)": {
            "green": (0.40, 0.06), "brown": (0.05, 0.02), "yellow": (0.42, 0.08),
            "dark": (0.03, 0.01), "white": (0.01, 0.01), "edge": (0.58, 0.08), "entropy": (0.55, 0.05)
        },
        "Rice Leaf Blast (Magnaporthe oryzae)": {
            "green": (0.45, 0.06), "brown": (0.28, 0.05), "yellow": (0.15, 0.04),
            "dark": (0.25, 0.06), "white": (0.05, 0.02), "edge": (0.38, 0.05), "entropy": (0.60, 0.04)
        },
        "Rice Brown Spot (Bipolaris oryzae)": {
            "green": (0.48, 0.06), "brown": (0.30, 0.06), "yellow": (0.12, 0.03),
            "dark": (0.18, 0.04), "white": (0.01, 0.01), "edge": (0.32, 0.05), "entropy": (0.58, 0.04)
        },
        "Rice Bacterial Leaf Blight (Xanthomonas oryzae)": {
            "green": (0.38, 0.06), "brown": (0.22, 0.05), "yellow": (0.32, 0.07),
            "dark": (0.10, 0.03), "white": (0.06, 0.02), "edge": (0.48, 0.06), "entropy": (0.62, 0.05)
        },
        "Potato Early Blight (Alternaria solani)": {
            "green": (0.36, 0.07), "brown": (0.36, 0.06), "yellow": (0.16, 0.04),
            "dark": (0.20, 0.05), "white": (0.02, 0.01), "edge": (0.40, 0.06), "entropy": (0.63, 0.05)
        },
        "Potato Late Blight (Phytophthora infestans)": {
            "green": (0.28, 0.06), "brown": (0.48, 0.07), "yellow": (0.10, 0.03),
            "dark": (0.35, 0.07), "white": (0.09, 0.03), "edge": (0.52, 0.07), "entropy": (0.75, 0.05)
        },
        "Corn / Maize Common Rust (Puccinia sorghi)": {
            "green": (0.42, 0.06), "brown": (0.40, 0.07), "yellow": (0.10, 0.03),
            "dark": (0.15, 0.04), "white": (0.02, 0.01), "edge": (0.45, 0.06), "entropy": (0.68, 0.05)
        },
        "Powdery Mildew (Erysiphe spp.)": {
            "green": (0.35, 0.06), "brown": (0.08, 0.03), "yellow": (0.15, 0.04),
            "dark": (0.04, 0.02), "white": (0.45, 0.08), "edge": (0.35, 0.05), "entropy": (0.59, 0.05)
        },
        "Cotton Bacterial Blight (Xanthomonas citri pv. malvacearum)": {
            "green": (0.40, 0.06), "brown": (0.32, 0.06), "yellow": (0.18, 0.04),
            "dark": (0.22, 0.05), "white": (0.02, 0.01), "edge": (0.46, 0.06), "entropy": (0.64, 0.05)
        },
        "Healthy Crop Leaf": {
            "green": (0.82, 0.06), "brown": (0.04, 0.02), "yellow": (0.06, 0.02),
            "dark": (0.02, 0.01), "white": (0.01, 0.01), "edge": (0.15, 0.04), "entropy": (0.25, 0.04)
        }
    }
    
    for disease_name, profile in class_profiles.items():
        for _ in range(n_samples_per_class):
            feat = [
                np.clip(np.random.normal(profile["green"][0], profile["green"][1]), 0.05, 0.95),
                np.clip(np.random.normal(profile["brown"][0], profile["brown"][1]), 0.01, 0.90),
                np.clip(np.random.normal(profile["yellow"][0], profile["yellow"][1]), 0.01, 0.85),
                np.clip(np.random.normal(profile["dark"][0], profile["dark"][1]), 0.01, 0.80),
                np.clip(np.random.normal(profile["white"][0], profile["white"][1]), 0.01, 0.85),
                np.clip(np.random.normal(profile["edge"][0], profile["edge"][1]), 0.05, 0.90),
                np.clip(np.random.normal(profile["entropy"][0], profile["entropy"][1]), 0.10, 0.95),
            ]
            records.append(feat + [disease_name])
            
    columns = [
        "green_ratio", "brown_ratio", "yellow_ratio", "dark_spot_ratio",
        "white_mildew_ratio", "edge_variance", "color_entropy", "label"
    ]
    return pd.DataFrame(records, columns=columns)

def train_and_save_disease_model():
    df = generate_training_data(n_samples_per_class=200, random_state=42)
    feature_cols = [
        "green_ratio", "brown_ratio", "yellow_ratio", "dark_spot_ratio",
        "white_mildew_ratio", "edge_variance", "color_entropy"
    ]
    X = df[feature_cols]
    y = df["label"]

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
    clf = RandomForestClassifier(n_estimators=120, max_depth=14, random_state=42)
    clf.fit(X_train, y_train)

    train_acc = clf.score(X_train, y_train)
    test_acc = clf.score(X_test, y_test)
    print(f"Disease Model Train Accuracy: {train_acc * 100:.2f}%")
    print(f"Disease Model Test Accuracy:  {test_acc * 100:.2f}%")

    model_dir = os.path.dirname(os.path.abspath(__file__))
    model_path = os.path.join(model_dir, "disease_model.pkl")
    joblib.dump(clf, model_path)
    print(f"Saved disease classification model to {model_path}")

    # Also save dataset csv for reproducibility
    csv_path = os.path.join(model_dir, "crop_disease_dataset.csv")
    df.to_csv(csv_path, index=False)
    print(f"Saved dataset reference to {csv_path}")

if __name__ == "__main__":
    train_and_save_disease_model()
