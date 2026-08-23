CALIBRATION_VERSION = "EXECUTIVE_FORECAST_CALIBRATION/v1"

def calibrate_forecast(*, predicted, actual, tolerance=0.10):
    if predicted is None or actual is None:
        return {"calibration_state":"UNKNOWN","error_ratio":None}
    if predicted == 0:
        if actual == 0:
            return {"calibration_state":"WELL_CALIBRATED","error_ratio":0.0}
        return {"calibration_state":"UNKNOWN","error_ratio":None}
    error = (actual - predicted) / abs(predicted)
    if abs(error) <= tolerance:
        state = "WELL_CALIBRATED"
    elif error < 0:
        state = "OVER_ESTIMATED"
    else:
        state = "UNDER_ESTIMATED"
    return {"calibration_state":state,"error_ratio":round(error,6)}
