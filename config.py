"""We made Configuration for simplicity.This way we gather the relevant data for the analysis in one place,
so no one has to route through a bunch of numbers.If we need to change any thresholds we can do it here. This keep everything clean"""
from pathlib import Path

ROOT_DIR = Path(__file__).parent                # We set up a ROOT_DIR so that the code fetches files from the project, even if its on different computers or stored a different place.
                                            #--> __file__ is the name of this file and ROOT is the project it sits in.
INPUT_DIR = ROOT_DIR / "input"                  # This line allows the code to find the path to the input files we intend to use (the data we need)
OUTPUT_DIR = ROOT_DIR / "output"                # This line allows the code to find the path to the output file we want to create with our results

DEFAULT_NACE_PREFIX = "42"                   # NACE is the standard industry code ("næringskode"). "42" covers civil engineering, incl. 42.11 road building
                                             # -->and 42.99 other civil engineering, which is what we focused on, as road contractors are registered under both codes.

# The point of adding drive speed and detour factor is because the data only gives us latitude and longditude,
# so we wish to convert aerial distance to real driving time and distance.
DRIVE_SPEED_KMH = 55.0                        # Average driving speed is 55kmh (based on a quick google search).
                                              # -->It is arbitrary and can be set higher or lower, as long as it is the same number for all calculations.
DETOUR_FACTOR = 1.3                           # Detour factor set at 30%. We assume longer and winding roads compared to aerial distance.
                                            # -->Can be exchange with a more realistic number for more local measurements. Should not change the function of the model

# Catchment minutes is a measure of centrality, meaning that closer to cities there are more businesses to choose from closer to your location, so driving time is shorter.
# Other places there are fewer businesses close to your location, and likely they are positioned farther away from your location. This matrix below adjusts for that.
CATCHMENT_MINUTES = [(800,10),(600,20),(300,30),(0,45)]

CONTROL_THRESHOLD_PCT = 50                  # An owner controls the company completely if they own 50% or more of the company. If they own 50% or more in two companies,
                                            # it changes how we would calculate HHI. The reason this is important is due to how a group works. HHI in two companies is market shares squared.
                                            # For a group HHI is market shares added together and then squared. Companies by the same owner do not act against eachother

SCREEN_RULES = [(2000,150),(1000,250)]      # This matrix is meant to check for changes in HHI and its concentration. It will flag if at least one pair is met
                                            # "HHI of 2000 or more, AND an increase of 150 or more", or "HHI of 1000 or more, AND an increase of 250".
                                            # The EU standard is that HHI values below these thresholds likely is of no concern, but values above mean its worth looking into.

HHI_HIGH_LEVEL = 3000                       # The screen rules look past the markets with already high HHI, and will only look at changes.

TENDER_MIN_COUNT = 15                       # We set a threshold of at least 15 tenders in a buyers municipality. Too few and the numbers vary too much.
                                            # Too few creates an artificially high HHI, without having any real effect. This threshold solves for that.
TENDER_DELTA_HHI = 800                      # We set a much higher tender delta HHI threshold. The reason is due to tenders data being less even.
                                            # A few big tenders can create large changes to the HHI.

MIN_ESTABLISHMENTS = 2      # a local market needs at least 2 establishments to be flagged
DOMINANCE_SHARE = 50.0      # dominant = at least 50 % of the revenue ...
DOMINANCE_LEAD = 20.0       # ... at least 20 points ahead of number two ...
DOMINANCE_YEARS = 2         # ... for this many years in a row

# How severity is scaled from 0 to 1: an HHI increase of 800 or a level of 4000 counts as maximum
SEVERITY_DELTA_CAP = 800
SEVERITY_LEVEL_CAP = 4000