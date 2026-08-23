from executive_forecast_calibration import calibrate_forecast
assert calibrate_forecast(predicted=100,actual=102)["calibration_state"]=="WELL_CALIBRATED"
assert calibrate_forecast(predicted=100,actual=80)["calibration_state"]=="OVER_ESTIMATED"
print("EI_874_CALIBRATION_GATE_PASS = True")