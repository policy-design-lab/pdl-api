import json
import logging
import os
import html
from collections import OrderedDict
from app.controllers.configs import Config as cfg
from app.models.county import County
from flask import request, Response
from sqlalchemy import func, desc, Numeric, BigInteger, Integer, text, or_, and_

import app.utils.jsonutils as jsonutils
import app.utils.rest_handlers as rs_handlers
from app.models.db import Session
from app.models.payment import Payment
from app.models.payment_by_counties import PaymentByCounty
from app.models.practice import Practice
from app.models.program import Program
from app.models.practice_category import PracticeCategory
from app.models.state import State
from app.models.statecode import StateCode
from app.models.sub_subprogram import SubSubProgram
from app.models.subprogram import SubProgram
from app.models.subtitle import Subtitle
from app.models.title import Title
from app.models.commodity import Commodity
from collections import defaultdict
import pandas as pd

LANDING_PAGE_DATA_PATH = os.path.join("controllers", "data", "landingpage")
ALLPROGRAM_DATA_JSON = "allprograms.json"
SUMMARY_DATA_JSON = "summary.json"
YIELDS_DATA_PATH = os.path.join("controllers", "data", "yields")
FSA_YIELDS_DATA_JSON = "fsaYields.json"
RMA_YIELDS_DATA_JSON = "rmaYields.json"

TITLE_I_DATA_PATH = os.path.join("controllers", "data", "title-i")
I_SUBTITLE_A_DATA_PATH = os.path.join(TITLE_I_DATA_PATH, "subtitle-a")
ARC_PLC_DATA_JSON = "arc_plc_payments_current.json.gz"
ARC_PLC_CURRENT_OBBBA_DATA_JSON = "arc_plc_payments_current_obbba.json.gz" # These variable namings will need to be updated the naming once we finalize the scenario names.
ARC_PLC_PROPOSED_OBBBA_DATA_JSON = "arc_plc_payments_proposed_obbba.json.gz"
I_PROPOSALS_SUBTITLE_A_DATA_PATH = os.path.join(TITLE_I_DATA_PATH, "proposals", "subtitle-a")
ARC_PLC_PROPOSAL_DATA_JSON = "arc_plc_payments_proposed.json.gz"
I_SUBTITLE_D_DATA_PATH = os.path.join(TITLE_I_DATA_PATH, "subtitle-d")
I_SUBTITLE_E_DATA_PATH = os.path.join(TITLE_I_DATA_PATH, "subtitle-e")

TITLE_II_DATA_PATH = os.path.join("controllers", "data", "title-ii")
II_EQIP_DATA_PATH = os.path.join(TITLE_II_DATA_PATH, "programs", "eqip")
II_EQIP_IRA_DATA_PATH = os.path.join(TITLE_II_DATA_PATH, "programs", "eqip-ira")
EQIP_IRA_STATE_DISTRIBUTION_DATA_JSON = "eqip_ira_state_distribution.json"
EQIP_IRA_SUMMARY_DATA_JSON = "eqip_ira_summary.json"
EQIP_IRA_PRACTICE_CATEGORIES_DATA_JSON = "eqip_ira_practices.json"
EQIP_IRA_AGGREGATE_DATA_JSON = "eqip_ira_aggregated_prediction.json"
II_CSP_DATA_PATH = os.path.join(TITLE_II_DATA_PATH, "programs", "csp")
II_CSP_IRA_DATA_PATH = os.path.join(TITLE_II_DATA_PATH, "programs", "csp-ira")
CSP_IRA_STATE_DISTRIBUTION_DATA_JSON = "csp_ira_state_distribution.json"
CSP_IRA_SUMMARY_DATA_JSON = "csp_ira_summary.json"
CSP_IRA_PRACTICE_CATEGORIES_DATA_JSON = "csp_ira_practices.json"
CSP_IRA_AGGREGATE_DATA_JSON = "csp_ira_aggregated_prediction.json"
II_CRP_DATA_PATH = os.path.join(TITLE_II_DATA_PATH, "programs", "crp")
II_ACEP_DATA_PATH = os.path.join(TITLE_II_DATA_PATH, "programs", "acep")
II_RCPP_DATA_PATH = os.path.join(TITLE_II_DATA_PATH, "programs", "rcpp")
II_PROPOSALS_2024_HOUSE_EQIP_DATA_PATH = os.path.join(TITLE_II_DATA_PATH, "proposals", "2024", "house", "eqip")
HOUSE_PREDICTED_DATA_JSON = "house_outlay_max.json"
HOUSE_PREDICTED_PRACTICE_CATEGORIES_DATA_JSON = "house_outlay_practices.json"
TITLE_IV_DATA_PATH = os.path.join("controllers", "data", "title-iv")
IV_SNAP_DATA_PATH = os.path.join(TITLE_IV_DATA_PATH, "programs", "snap")

TITLE_XI_DATA_PATH = os.path.join("controllers", "data", "title-xi")
XI_CROP_INS_DATA_PATH = os.path.join(TITLE_XI_DATA_PATH, "programs", "crop-insurance")

SOYBEANS_POLICY_DATA_PATH = os.path.join("controllers", "data", "policy", "soybeans")
COMMODITY_DEMAND_DATA_CSV = "china_pork_poultry_demand.csv"
SOCIOECONOMIC_DATA_CSV = "china_socioeconomic_data.csv"
MARKETBALANCE_DATA_CSV = "soybeans_marketbalance_data.csv"
US_PLANTED_ACRES_DATA_CSV = "us_plantedacres_soybeans_2012_2025.csv"
US_PLANTED_ACRES_DATA_JSON = "us_plantedacres_soybeans_2012_2025.json.gz"
BR_PLANTED_ACRES_DATA_CSV = "brazil_plantedacres_soybeans_2005_2024.csv"
BR_PLANTED_ACRES_DATA_JSON = "brazil_plantedacres_soybeans_2005_2024.json.gz"
BR_MUNICIPALITY_MAPPING_CSV = "brazil_IBGEGeoIDs.csv"
SOYBEAN_EXPORTS_JSON = "soybean_exports_china.json"

TITLE_I_NAME = "Title I: Commodities"
TITLE_II_NAME = "Title II: Conservation"
TITLE_IV_NAME = "Title IV: Nutrition"
TITLE_XI_NAME = "Title XI: Crop Insurance"

TITLE_I_SUBTITLE_A_NAME = "Total Commodities Programs, Subtitle A"
TITLE_I_SUBTITLE_D_NAME = "Dairy Margin Coverage, Subtitle D"
TITLE_I_SUBTITLE_E_NAME = "Supplemental Agricultural Disaster Assistance, Subtitle E"
TITLE_II_EQIP_PROGRAM_NAME = "Environmental Quality Incentives Program (EQIP)"
TITLE_II_CSP_PROGRAM_NAME = "Conservation Stewardship Program (CSP)"
TITLE_II_CRP_PROGRAM_NAME = "Conservation Reserve Program (CRP)"
TITLE_II_ACEP_PROGRAM_NAME = "Agricultural Conservation Easement Program (ACEP)"
TITLE_II_RCPP_PROGRAM_NAME = "Regional Conservation Partnership Program (RCPP)"
TITLE_IV_SNAP_PROGRAM_NAME = "Supplemental Nutrition Assistance Program (SNAP)"
TITLE_XI_CROP_INSURANCE_PROGRAM_NAME = "Crop Insurance"

def search():
    out_json = jsonutils.create_test_message()

    return out_json


# GET all the entries from summary table
def summary_search():
    endpoint_response = generate_summary_response(cfg.ALL_PROGRAMS_START_YEAR, cfg.ALL_PROGRAMS_END_YEAR)
    return endpoint_response


# GET all the entries from states table
def states_search(code=None, fips=None):
    # there is no code or no fips
    if not code and not fips:
        states = State.query.all()
        results = [construct_state_result(state) for state in states]
        return results

    # yes code and no fips
    elif code is not None and not fips:
        states = State.query.filter_by(state_code=code.upper()).all()
        results = [construct_state_result(state) for state in states]
        return results

    # no code and yes fips
    elif not code and fips is not None:
        states = State.query.filter_by(state_fips=fips).all()
        results = [construct_state_result(state) for state in states]
        return results

    # yes code and yes fips
    elif code is not None and fips is not None:
        states = State.query.filter((State.state_fips == fips) & (State.state_code == code.upper())).all()
        results = [construct_state_result(state) for state in states]
        return results

    # none of them
    else:
        msg = {
            "reason": "The query is not correct.",
            "error": "Bad Request: " + request.url,
        }
        logging.error("States " + json.dumps(msg))
        return rs_handlers.bad_request(msg)


# GET states by state code
def states_get(statecode=None):
    if not statecode:
        msg = {
            "reason": "Must provide name abbreviation",
            "error": "Bad Request: " + request.url,
        }
        logging.error("State " + json.dumps(msg))
        return rs_handlers.bad_request(msg)
    else:
        state = State.query.filter_by(state_code=statecode.upper()).first()
        if state is None:
            msg = {
                "reason": "No record for the given state code " + statecode,
                "error": "Not found: " + request.url,
            }
            logging.error("State" + json.dumps(msg))
            return rs_handlers.not_found(msg)
        else:
            result = construct_state_result(state)
            return result


# GET all the entries from statecodes table
def statecodes_search(code=None, name=None):
    # there is no code or no name
    if not code and not name:
        states = StateCode.query.all()
        results = [construct_statecode_result(state) for state in states]
        return results

    # yes code and no name
    elif code is not None and not name:
        states = StateCode.query.filter_by(state_code=code.upper()).all()
        results = [construct_statecode_result(state) for state in states]
        return results

    # no code and yes name
    elif not code and name is not None:
        states = StateCode.query.filter_by(state_name=name).all()
        results = [construct_statecode_result(state) for state in states]
        return results

    # yes code and yes name
    elif code is not None and name is not None:
        states = StateCode.query.filter((StateCode.state_name == name) & (StateCode.state_code == code.upper())).all()
        results = [construct_statecode_result(state) for state in states]
        return results

    # none of them
    else:
        msg = {
            "reason": "The query is not correct.",
            "error": "Bad Request: " + request.url,
        }
        logging.error("States " + json.dumps(msg))
        return rs_handlers.bad_request(msg)


# GET all the entries from states table
def allprograms_search():
    endpoint_response = generate_allprograms_response(cfg.ALL_PROGRAMS_START_YEAR, cfg.ALL_PROGRAMS_END_YEAR)
    return endpoint_response

# /pdl/yields:
def yields_search(program=None, crop=None):
    if program == "FSA" and (crop == "corn" or crop == "soybean"):
        fsayields_data = os.path.join(YIELDS_DATA_PATH, FSA_YIELDS_DATA_JSON)

        # open file
        with open(fsayields_data, 'r') as json_data:
            file_data = json_data.read()

            # parse file
            data_json = json.loads(file_data, object_pairs_hook=OrderedDict)

            return data_json[crop]

    elif program == "RMA" and (crop == "corn" or crop == "soybean"):
        rmayields_data = os.path.join(YIELDS_DATA_PATH, RMA_YIELDS_DATA_JSON)

        # open file
        with open(rmayields_data, 'r') as json_data:
            file_data = json_data.read()

            # parse file
            data_json = json.loads(file_data, object_pairs_hook=OrderedDict)

            return data_json[crop]
    else:
        msg = {
            "reason": "Could not find the program and crop yield data for " + program + " and " + crop ,
            "error": "Not found: " + request.url,
        }
        logging.error("Could not find program and crop yield data: " + json.dumps(msg))
        return rs_handlers.not_found(msg)



# /pdl/titles/title-i/summary:
def titles_title_i_summary_search():
    min_year, max_year = cfg.TITLE_I_START_YEAR, cfg.TITLE_I_END_YEAR
    start_year = request.args.get('start_year', type=int, default=min_year)
    end_year = request.args.get('end_year', type=int, default=max_year)

    title_id = get_title_id(TITLE_I_NAME)
    if title_id is None:
        msg = {
            "reason": "No record for the given title name " + TITLE_I_NAME,
            "error": "Not found: " + request.url,
        }
        logging.error("Title I: " + json.dumps(msg))
        return rs_handlers.not_found(msg)

    if start_year and end_year and start_year > end_year:
        start_year, end_year = min_year, max_year  # Return all data if invalid range

    if start_year is None:
        start_year = min_year  # Default to the earliest available year

    if end_year is None:
        end_year = max_year  # Default to latest available year

    endpoint_response = generate_title_i_total_summary_response(title_id, start_year, end_year)
    return endpoint_response


# /pdl/titles/title-i/state-distribution:
def titles_title_i_state_distribution_search():
    min_year, max_year = cfg.TITLE_I_START_YEAR, cfg.TITLE_I_END_YEAR
    start_year = request.args.get('start_year', type=int, default=min_year)
    end_year = request.args.get('end_year', type=int, default=max_year)

    title_id = get_title_id(TITLE_I_NAME)
    if title_id is None:
        msg = {
            "reason": "No record for the given title name " + TITLE_I_NAME,
            "error": "Not found: " + request.url,
        }
        logging.error("Title I: " + json.dumps(msg))
        return rs_handlers.not_found(msg)

    if start_year and end_year and start_year > end_year:
        start_year, end_year = min_year, max_year  # Reset to full range if invalid

    if start_year is None:
        start_year = min_year  # Default to the earliest available year

    if end_year is None:
        end_year = max_year  # Default to latest available year

    endpoint_response = generate_title_i_total_state_distribution_response(title_id, start_year, end_year)
    return endpoint_response

# /pdl/titles/title-i/county-distribution:
def titles_title_i_county_distribution_search():
    min_year, max_year = cfg.TITLE_I_START_YEAR, cfg.TITLE_I_END_YEAR
    start_year = request.args.get('start_year', type=int, default=min_year)
    end_year = request.args.get('end_year', type=int, default=max_year)

    title_id = get_title_id(TITLE_I_NAME)
    if title_id is None:
        msg = {
            "reason": "No record for the given title name " + TITLE_I_NAME,
            "error": "Not found: " + request.url,
        }
        logging.error("Title I: " + json.dumps(msg))
        return rs_handlers.not_found(msg)

    if start_year and end_year and start_year > end_year:
        start_year, end_year = min_year, max_year  # Reset to full range if invalid

    if start_year is None:
        start_year = min_year  # Default to the earliest available year

    if end_year is None:
        end_year = max_year  # Default to latest available year

    endpoint_response = generate_title_i_total_county_distribution_response(title_id, start_year, end_year)
    return endpoint_response


# /pdl/titles/title-i/subtitles/subtitle-a/state-distribution:
def titles_title_i_subtitles_subtitle_a_state_distribution_search():
    subtitle_id = get_subtitle_id(TITLE_I_SUBTITLE_A_NAME)
    if subtitle_id is None:
        msg = {
            "reason": "No record for the given subtitle name " + TITLE_I_SUBTITLE_A_NAME,
            "error": "Not found: " + request.url,
        }
        logging.error("Subtitle A: " + json.dumps(msg))
        return rs_handlers.not_found(msg)

    min_year, max_year = cfg.TITLE_I_START_YEAR, cfg.TITLE_I_END_YEAR
    start_year = request.args.get('start_year', type=int, default=min_year)
    end_year = request.args.get('end_year', type=int, default=max_year)

    if start_year and end_year and start_year > end_year:
        start_year, end_year = min_year, max_year  # Reset to full range if invalid

    if start_year is None:
        start_year = min_year  # Default to the earliest available year

    if end_year is None:
        end_year = max_year  # Default to latest available year

    endpoint_response = generate_title_i_state_distribution_response(subtitle_id, start_year, end_year)
    return endpoint_response

# /pdl/titles/title-i/subtitles/subtitle-a/county-distribution:
def titles_title_i_subtitles_subtitle_a_county_distribution_search():
    subtitle_id = get_subtitle_id(TITLE_I_SUBTITLE_A_NAME)
    if subtitle_id is None:
        msg = {
            "reason": "No record for the given subtitle name " + TITLE_I_SUBTITLE_A_NAME,
            "error": "Not found: " + request.url,
        }
        logging.error("Title I Subtitle A: " + json.dumps(msg))
        return rs_handlers.not_found(msg)

    min_year, max_year = cfg.TITLE_I_START_YEAR, cfg.TITLE_I_END_YEAR
    start_year = request.args.get('start_year', type=int, default=min_year)
    end_year = request.args.get('end_year', type=int, default=max_year)

    if start_year and end_year and start_year > end_year:
        start_year, end_year = min_year, max_year  # Reset to full range if invalid

    if start_year is None:
        start_year = min_year  # Default to the earliest available year

    if end_year is None:
        end_year = max_year  # Default to latest available year

    endpoint_response = generate_title_i_subtitle_county_distribution_response(subtitle_id, start_year, end_year)
    return endpoint_response

# /pdl/titles/title-i/subtitles/subtitle-a/summary:
def titles_title_i_subtitles_subtitle_a_summary_search():
    subtitle_id = get_subtitle_id(TITLE_I_SUBTITLE_A_NAME)
    if subtitle_id is None:
        msg = {
            "reason": "No record for the given subtitle name " + TITLE_I_SUBTITLE_A_NAME,
            "error": "Not found: " + request.url,
        }
        logging.error("Subtitle A: " + json.dumps(msg))
        return rs_handlers.not_found(msg)

    min_year, max_year = cfg.TITLE_I_START_YEAR, cfg.TITLE_I_END_YEAR
    start_year = request.args.get('start_year', type=int, default=min_year)
    end_year = request.args.get('end_year', type=int, default=max_year)

    if start_year and end_year and start_year > end_year:
        start_year, end_year = min_year, max_year  # Reset to full range if invalid

    if start_year is None:
        start_year = min_year  # Default to the earliest available year

    if end_year is None:
        end_year = max_year  # Default to latest available year

    endpoint_response = generate_title_i_summary_response(subtitle_id, start_year, end_year)
    return endpoint_response


# /pdl/titles/title-i/subtitles/subtitle-d/state-distribution:
def titles_title_i_subtitles_subtitle_d_state_distribution_search():
    subtitle_id = get_subtitle_id(TITLE_I_SUBTITLE_D_NAME)
    if subtitle_id is None:
        msg = {
            "reason": "No record for the given subtitle name " + TITLE_I_SUBTITLE_D_NAME,
            "error": "Not found: " + request.url,
        }
        logging.error("Subtitle D: " + json.dumps(msg))
        return rs_handlers.not_found(msg)

    min_year, max_year = cfg.TITLE_I_START_YEAR, cfg.TITLE_I_END_YEAR
    start_year = request.args.get('start_year', type=int, default=min_year)
    end_year = request.args.get('end_year', type=int, default=max_year)

    if start_year and end_year and start_year > end_year:
        start_year, end_year = min_year, max_year  # Reset to full range if invalid

    if start_year is None:
        start_year = min_year  # Default to the earliest available year

    if end_year is None:
        end_year = max_year  # Default to latest available year

    endpoint_response = generate_title_i_state_distribution_response(subtitle_id, start_year, end_year)
    return endpoint_response

# /pdl/titles/title-i/subtitles/subtitle-d/county-distribution
def titles_title_i_subtitles_subtitle_d_county_distribution_search():
    subtitle_id = get_subtitle_id(TITLE_I_SUBTITLE_D_NAME)
    if subtitle_id is None:
        msg = {
            "reason": "No record for the given subtitle name " + TITLE_I_SUBTITLE_D_NAME,
            "error": "Not found: " + request.url,
        }
        logging.error("Title I Subtitle D: " + json.dumps(msg))
        return rs_handlers.not_found(msg)

    min_year, max_year = cfg.TITLE_I_START_YEAR, cfg.TITLE_I_END_YEAR
    start_year = request.args.get('start_year', type=int, default=min_year)
    end_year = request.args.get('end_year', type=int, default=max_year)

    if start_year and end_year and start_year > end_year:
        start_year, end_year = min_year, max_year  # Reset to full range if invalid

    if start_year is None:
        start_year = min_year  # Default to the earliest available year

    if end_year is None:
        end_year = max_year  # Default to latest available year

    endpoint_response = generate_title_i_subtitle_county_distribution_response(subtitle_id, start_year, end_year)
    return endpoint_response

# /pdl/titles/title-i/subtitles/subtitle-d/summary:
def titles_title_i_subtitles_subtitle_d_summary_search():
    subtitle_id = get_subtitle_id(TITLE_I_SUBTITLE_D_NAME)
    if subtitle_id is None:
        msg = {
            "reason": "No record for the given subtitle name " + TITLE_I_SUBTITLE_D_NAME,
            "error": "Not found: " + request.url,
        }
        logging.error("Subtitle D: " + json.dumps(msg))
        return rs_handlers.not_found(msg)

    min_year, max_year = cfg.TITLE_I_START_YEAR, cfg.TITLE_I_END_YEAR
    start_year = request.args.get('start_year', type=int, default=min_year)
    end_year = request.args.get('end_year', type=int, default=max_year)

    if start_year and end_year and start_year > end_year:
        start_year, end_year = min_year, max_year  # Reset to full range if invalid

    if start_year is None:
        start_year = min_year  # Default to the earliest available year

    if end_year is None:
        end_year = max_year  # Default to latest available year

    endpoint_response = generate_title_i_summary_response(subtitle_id, start_year, end_year)
    return endpoint_response


# /pdl/titles/title-i/subtitles/subtitle-e/state-distribution:
def titles_title_i_subtitles_subtitle_e_state_distribution_search():
    subtitle_id = get_subtitle_id(TITLE_I_SUBTITLE_E_NAME)
    if subtitle_id is None:
        msg = {
            "reason": "No record for the given subtitle name " + TITLE_I_SUBTITLE_E_NAME,
            "error": "Not found: " + request.url,
        }
        logging.error("Subtitle E: " + json.dumps(msg))
        return rs_handlers.not_found(msg)

    min_year, max_year = cfg.TITLE_I_START_YEAR, cfg.TITLE_I_END_YEAR
    start_year = request.args.get('start_year', type=int, default=min_year)
    end_year = request.args.get('end_year', type=int, default=max_year)

    if start_year and end_year and start_year > end_year:
        start_year, end_year = min_year, max_year  # Reset to full range if invalid

    if start_year is None:
        start_year = min_year  # Default to the earliest available year

    if end_year is None:
        end_year = max_year  # Default to latest available year

    endpoint_response = generate_title_i_state_distribution_response(subtitle_id, start_year, end_year)
    return endpoint_response

# /pdl/titles/title-i/subtitles/subtitle-e/county-distribution
def titles_title_i_subtitles_subtitle_e_county_distribution_search():
    subtitle_id = get_subtitle_id(TITLE_I_SUBTITLE_E_NAME)
    if subtitle_id is None:
        msg = {
            "reason": "No record for the given subtitle name " + TITLE_I_SUBTITLE_E_NAME,
            "error": "Not found: " + request.url,
        }
        logging.error("Title I Subtitle E: " + json.dumps(msg))
        return rs_handlers.not_found(msg)

    min_year, max_year = cfg.TITLE_I_START_YEAR, cfg.TITLE_I_END_YEAR
    start_year = request.args.get('start_year', type=int, default=min_year)
    end_year = request.args.get('end_year', type=int, default=max_year)

    if start_year and end_year and start_year > end_year:
        start_year, end_year = min_year, max_year  # Reset to full range if invalid

    if start_year is None:
        start_year = min_year  # Default to the earliest available year

    if end_year is None:
        end_year = max_year  # Default to latest available year

    endpoint_response = generate_title_i_subtitle_county_distribution_response(subtitle_id, start_year, end_year)
    return endpoint_response

# /pdl/titles/title-i/subtitles/subtitle-e/summary:
def titles_title_i_subtitles_subtitle_e_summary_search():
    subtitle_id = get_subtitle_id(TITLE_I_SUBTITLE_E_NAME)
    if subtitle_id is None:
        msg = {
            "reason": "No record for the given subtitle name " + TITLE_I_SUBTITLE_E_NAME,
            "error": "Not found: " + request.url,
        }
        logging.error("Subtitle E: " + json.dumps(msg))
        return rs_handlers.not_found(msg)

    min_year, max_year = cfg.TITLE_I_START_YEAR, cfg.TITLE_I_END_YEAR
    start_year = request.args.get('start_year', type=int, default=min_year)
    end_year = request.args.get('end_year', type=int, default=max_year)

    if start_year and end_year and start_year > end_year:
        start_year, end_year = min_year, max_year  # Reset to full range if invalid

    if start_year is None:
        start_year = min_year  # Default to the earliest available year

    if end_year is None:
        end_year = max_year  # Default to latest available year

    endpoint_response = generate_title_i_summary_response(subtitle_id, start_year, end_year)
    return endpoint_response


# /pdl/titles/title-i/subtitles/subtitle-a/arc-plc-payments/current
def titles_title_i_subtitles_subtitle_a_arc_plc_payments_current_search():
    # set the file path
    arc_plc_current_data = os.path.join(I_SUBTITLE_A_DATA_PATH, ARC_PLC_DATA_JSON)

    with open(arc_plc_current_data, 'rb') as current_data:
        file_data = current_data.read()

    response = Response(file_data, mimetype='application/json')
    response.headers['Content-Encoding'] = 'gzip'
    return response

# /pdl/titles/title-i/subtitles/subtitle-a/arc-plc-payments/baseline
def titles_title_i_subtitles_subtitle_a_arc_plc_payments_baseline_search():
    # set the file path
    arc_plc_current_obbba_data = os.path.join(I_SUBTITLE_A_DATA_PATH, ARC_PLC_CURRENT_OBBBA_DATA_JSON)

    with open(arc_plc_current_obbba_data, 'rb') as current_obbba_data:
        file_data = current_obbba_data.read()

    response = Response(file_data, mimetype='application/json')
    response.headers['Content-Encoding'] = 'gzip'
    return response

# /pdl/titles/title-i/subtitles/subtitle-a/arc-plc-payments/obbba
def titles_title_i_subtitles_subtitle_a_arc_plc_payments_obbba_search():
    # set the file path
    arc_plc_proposed_obbba_data = os.path.join(I_PROPOSALS_SUBTITLE_A_DATA_PATH, ARC_PLC_PROPOSED_OBBBA_DATA_JSON)

    with open(arc_plc_proposed_obbba_data, 'rb') as proposed_obbba_data:
        file_data = proposed_obbba_data.read()

    response = Response(file_data, mimetype='application/json')
    response.headers['Content-Encoding'] = 'gzip'
    return response

# /pdl/titles/title-i/subtitles/subtitle-a/arc-plc-payments/proposed
def titles_title_i_subtitles_subtitle_a_arc_plc_payments_proposed_search():
    # set the file path
    arc_plc_proposed_data = os.path.join(I_PROPOSALS_SUBTITLE_A_DATA_PATH, ARC_PLC_PROPOSAL_DATA_JSON)

    with open(arc_plc_proposed_data, 'rb') as proposed_data:
        file_data = proposed_data.read()

    response = Response(file_data, mimetype='application/json')
    response.headers['Content-Encoding'] = 'gzip'
    return response

# /pdl/titles/title-ii/summary:
def titles_title_ii_summary_search():
    min_year, max_year = cfg.TITLE_II_START_YEAR, cfg.TITLE_II_END_YEAR
    start_year = request.args.get('start_year', type=int, default=min_year)
    end_year = request.args.get('end_year', type=int, default=max_year)

    title_id = get_title_id(TITLE_II_NAME)
    if title_id is None:
        msg = {
            "reason": "No record for the given title name " + TITLE_II_NAME,
            "error": "Not found: " + request.url,
        }
        logging.error("Title II: " + json.dumps(msg))
        return rs_handlers.not_found(msg)

    if start_year and end_year and start_year > end_year:
        start_year, end_year = min_year, max_year  # Return all data if invalid range

    if start_year is None:
        start_year = min_year  # Default to earliest available year

    if end_year is None:
        end_year = max_year  # Default to latest available year

    endpoint_response = generate_title_ii_total_summary_response(title_id, start_year, end_year)

    return endpoint_response


# /pdl/titles/title-ii/state-distribution:
def titles_title_ii_state_distribution_search():
    min_year, max_year = cfg.TITLE_II_START_YEAR, cfg.TITLE_II_END_YEAR
    start_year = request.args.get('start_year', type=int, default=min_year)
    end_year = request.args.get('end_year', type=int, default=max_year)

    title_id = get_title_id(TITLE_II_NAME)
    if title_id is None:
        msg = {
            "reason": "No record for the given title name " + TITLE_II_NAME,
            "error": "Not found: " + request.url,
        }
        logging.error("Title II: " + json.dumps(msg))
        return rs_handlers.not_found(msg)

    if start_year and end_year and start_year > end_year:
        start_year, end_year = min_year, max_year  # Return all data if invalid range

    if start_year is None:
        start_year = min_year  # Default to earliest available year

    if end_year is None:
        end_year = max_year  # Default to latest available year

    endpoint_response = generate_title_ii_total_state_distribution_response(title_id, start_year, end_year)

    return endpoint_response


# /pdl/titles/title-ii/programs/eqip/state-distribution
def titles_title_ii_programs_eqip_state_distribution_search(practice_code=None):
    min_year, max_year = cfg.TITLE_II_START_YEAR, cfg.TITLE_II_END_YEAR
    start_year = request.args.get('start_year', type=int, default=min_year)
    end_year = request.args.get('end_year', type=int, default=max_year)

    program_id = get_program_id(TITLE_II_EQIP_PROGRAM_NAME)
    if program_id is None:
        msg = {
            "reason": "No record for the given program name " + TITLE_II_EQIP_PROGRAM_NAME,
            "error": "Not found: " + request.url,
        }
        logging.error("EQIP: " + json.dumps(msg))
        return rs_handlers.not_found(msg)

    if start_year and end_year and start_year > end_year:
        start_year, end_year = min_year, max_year  # Return all data if invalid range

    if start_year is None:
        start_year = min_year  # Default to earliest available year

    if end_year is None:
        end_year = max_year  # Default to latest available year

    endpoint_response = generate_title_ii_state_distribution_response(program_id, start_year, end_year, practice_code=practice_code)

    return endpoint_response

# /pdl/titles/title-ii/programs/eqip/county-distribution
def titles_title_ii_programs_eqip_county_distribution_search(practice_code=None):
    min_year, max_year = cfg.TITLE_II_START_YEAR, cfg.TITLE_II_END_YEAR
    start_year = request.args.get('start_year', type=int, default=min_year)
    end_year = request.args.get('end_year', type=int, default=max_year)

    program_id = get_program_id(TITLE_II_EQIP_PROGRAM_NAME)
    if program_id is None:
        msg = {
            "reason": "No record for the given program name " + TITLE_II_EQIP_PROGRAM_NAME,
            "error": "Not found: " + request.url,
        }
        logging.error("EQIP: " + json.dumps(msg))
        return rs_handlers.not_found(msg)

    if start_year and end_year and start_year > end_year:
        start_year, end_year = min_year, max_year  # Return all data if invalid range

    if start_year is None:
        start_year = min_year  # Default to earliest available year

    if end_year is None:
        end_year = max_year  # Default to latest available year

    endpoint_response = generate_title_ii_county_distribution_response(program_id, start_year, end_year, practice_code=practice_code)

    return rs_handlers.gzip_json_response(endpoint_response)

# /pdl/titles/title-ii/programs/eqip/summary
def titles_title_ii_programs_eqip_summary_search():
    min_year, max_year = cfg.TITLE_II_START_YEAR, cfg.TITLE_II_END_YEAR
    start_year = request.args.get('start_year', type=int, default=min_year)
    end_year = request.args.get('end_year', type=int, default=max_year)

    program_id = get_program_id(TITLE_II_EQIP_PROGRAM_NAME)
    if program_id is None:
        msg = {
            "reason": "No record for the given program name " + TITLE_II_EQIP_PROGRAM_NAME,
            "error": "Not found: " + request.url,
        }
        logging.error("EQIP: " + json.dumps(msg))
        return rs_handlers.not_found(msg)

    if start_year and end_year and start_year > end_year:
        start_year, end_year = min_year, max_year  # Return all data if invalid range

    if start_year is None:
        start_year = min_year  # Default to earliest available year

    if end_year is None:
        end_year = max_year  # Default to latest available year

    endpoint_response = generate_title_ii_summary_response(program_id, start_year, end_year)

    return endpoint_response


# /pdl/titles/title-ii/programs/eqip/practice-names
def titles_title_ii_programs_eqip_practice_names_search():
    min_year, max_year = cfg.TITLE_II_START_YEAR, cfg.TITLE_II_END_YEAR
    start_year = request.args.get('start_year', type=int, default=min_year)
    end_year = request.args.get('end_year', type=int, default=max_year)

    program_id = get_program_id(TITLE_II_EQIP_PROGRAM_NAME)
    if program_id is None:
        msg = {
            "reason": "No record for the given program name " + TITLE_II_EQIP_PROGRAM_NAME,
            "error": "Not found: " + request.url,
        }
        logging.error("EQIP: " + json.dumps(msg))
        return rs_handlers.not_found(msg)

    if start_year and end_year and start_year > end_year:
        start_year, end_year = min_year, max_year  # Return all data if invalid range

    if start_year is None:
        start_year = min_year  # Default to earliest available year

    if end_year is None:
        end_year = max_year  # Default to latest available year


    endpoint_response = generate_title_ii_practice_names_response(program_id, start_year, end_year)

    return endpoint_response


# /pdl/titles/title-ii/programs/eqip-ira/state-distribution
def titles_title_ii_programs_eqip_ira_state_distribution_search():
    # set the file path
    eqip_ira_data = os.path.join(II_EQIP_IRA_DATA_PATH, EQIP_IRA_STATE_DISTRIBUTION_DATA_JSON)

    # open file
    with open(eqip_ira_data, 'r') as map_data:
        file_data = map_data.read()

        # parse file
        data_json = json.loads(file_data, object_pairs_hook=OrderedDict)

        return data_json


# /pdl/titles/title-ii/programs/eqip-ira/summary
def titles_title_ii_programs_eqip_ira_summary_search():
    # set the file path
    eqip_ira_data = os.path.join(II_EQIP_IRA_DATA_PATH, EQIP_IRA_SUMMARY_DATA_JSON)

    # open file
    with open(eqip_ira_data, 'r') as map_data:
        file_data = map_data.read()

        # parse file
        data_json = json.loads(file_data, object_pairs_hook=OrderedDict)

        return data_json


# /pdl/titles/title-ii/programs/eqip-ira/practice-names
def titles_title_ii_programs_eqip_ira_practice_names_search():
    # set the file path
    eqip_ira_data = os.path.join(II_EQIP_IRA_DATA_PATH, EQIP_IRA_PRACTICE_CATEGORIES_DATA_JSON)

    # open file
    with open(eqip_ira_data, 'r') as map_data:
        file_data = map_data.read()

        # parse file
        data_json = json.loads(file_data, object_pairs_hook=OrderedDict)

        return data_json


# /pdl/titles/title-ii/programs/eqip-ira/predicted
def titles_title_ii_programs_eqip_ira_predicted_search():
    # set the file path
    eqip_ira_data = os.path.join(II_EQIP_IRA_DATA_PATH, EQIP_IRA_AGGREGATE_DATA_JSON)

    # open file
    with open(eqip_ira_data, 'r') as map_data:
        file_data = map_data.read()

        # parse file
        data_json = json.loads(file_data, object_pairs_hook=OrderedDict)

        return data_json

# /pdl/titles/title-ii/programs/csp/county-distribution
def titles_title_ii_programs_csp_county_distribution_search(practice_code=None):
    min_year, max_year = cfg.TITLE_II_START_YEAR, cfg.TITLE_II_END_YEAR
    start_year = request.args.get('start_year', type=int, default=min_year)
    end_year = request.args.get('end_year', type=int, default=max_year)

    program_id = get_program_id(TITLE_II_CSP_PROGRAM_NAME)
    if program_id is None:
        msg = {
            "reason": "No record for the given program name " + TITLE_II_CSP_PROGRAM_NAME,
            "error": "Not found: " + request.url,
        }
        logging.error("CSP: " + json.dumps(msg))
        return rs_handlers.not_found(msg)

    if start_year and end_year and start_year > end_year:
        start_year, end_year = min_year, max_year  # Return all data if invalid range

    if start_year is None:
        start_year = min_year  # Default to earliest available year

    if end_year is None:
        end_year = max_year  # Default to latest available year

    endpoint_response = generate_title_ii_county_distribution_response(program_id, start_year, end_year, practice_code=practice_code)

    return rs_handlers.gzip_json_response(endpoint_response)

# /pdl/titles/title-ii/programs/csp/state-distribution
def titles_title_ii_programs_csp_state_distribution_search(practice_code=None):
    min_year, max_year = cfg.TITLE_II_START_YEAR, cfg.TITLE_II_END_YEAR
    start_year = request.args.get('start_year', type=int, default=min_year)
    end_year = request.args.get('end_year', type=int, default=max_year)

    program_id = get_program_id(TITLE_II_CSP_PROGRAM_NAME)
    if program_id is None:
        msg = {
            "reason": "No record for the given program name " + TITLE_II_CSP_PROGRAM_NAME,
            "error": "Not found: " + request.url,
        }
        logging.error("CSP: " + json.dumps(msg))
        return rs_handlers.not_found(msg)

    if start_year and end_year and start_year > end_year:
        start_year, end_year = min_year, max_year  # Return all data if invalid range

    if start_year is None:
        start_year = min_year  # Default to earliest available year

    if end_year is None:
        end_year = max_year  # Default to latest available year

    endpoint_response = generate_title_ii_state_distribution_response(program_id, start_year, end_year, practice_code=practice_code)

    return endpoint_response


# /pdl/titles/title-ii/programs/csp/summary
def titles_title_ii_programs_csp_summary_search():
    min_year, max_year = cfg.TITLE_II_START_YEAR, cfg.TITLE_II_END_YEAR
    start_year = request.args.get('start_year', type=int, default=min_year)
    end_year = request.args.get('end_year', type=int, default=max_year)

    program_id = get_program_id(TITLE_II_CSP_PROGRAM_NAME)
    if program_id is None:
        msg = {
            "reason": "No record for the given program name " + TITLE_II_CSP_PROGRAM_NAME,
            "error": "Not found: " + request.url,
        }
        logging.error("CSP: " + json.dumps(msg))
        return rs_handlers.not_found(msg)

    if start_year and end_year and start_year > end_year:
        start_year, end_year = min_year, max_year  # Return all data if invalid range

    if start_year is None:
        start_year = min_year  # Default to earliest available year

    if end_year is None:
        end_year = max_year  # Default to latest available year

    endpoint_response = generate_title_ii_summary_response(program_id, start_year, end_year)

    return endpoint_response


# /pdl/titles/title-ii/programs/eqip/practice-names
def titles_title_ii_programs_csp_practice_names_search():
    min_year, max_year = cfg.TITLE_II_START_YEAR, cfg.TITLE_II_END_YEAR
    start_year = request.args.get('start_year', type=int, default=min_year)
    end_year = request.args.get('end_year', type=int, default=max_year)

    program_id = get_program_id(TITLE_II_CSP_PROGRAM_NAME)
    if program_id is None:
        msg = {
            "reason": "No record for the given program name " + TITLE_II_CSP_PROGRAM_NAME,
            "error": "Not found: " + request.url,
        }
        logging.error("EQIP: " + json.dumps(msg))
        return rs_handlers.not_found(msg)

    if start_year and end_year and start_year > end_year:
        start_year, end_year = min_year, max_year  # Return all data if invalid range

    if start_year is None:
        start_year = min_year  # Default to earliest available year

    if end_year is None:
        end_year = max_year  # Default to latest available year

    endpoint_response = generate_title_ii_practice_names_response(program_id, start_year, end_year)

    return endpoint_response


# /pdl/titles/title-ii/programs/csp_ira/state-distribution
def titles_title_ii_programs_csp_ira_state_distribution_search():
    # set the file path
    csp_ira_data = os.path.join(II_CSP_IRA_DATA_PATH, CSP_IRA_STATE_DISTRIBUTION_DATA_JSON)

    # open file
    with open(csp_ira_data, 'r') as state_distribution_data:
        file_data = state_distribution_data.read()

        # parse file
        data_json = json.loads(file_data, object_pairs_hook=OrderedDict)

        return data_json


# /pdl/titles/title-ii/programs/csp-ira/summary
def titles_title_ii_programs_csp_ira_summary_search():
    # set the file path
    csp_ira_data = os.path.join(II_CSP_IRA_DATA_PATH, CSP_IRA_SUMMARY_DATA_JSON)

    # open file
    with open(csp_ira_data, 'r') as summary_data:
        file_data = summary_data.read()

        # parse file
        data_json = json.loads(file_data, object_pairs_hook=OrderedDict)

        return data_json


# /pdl/titles/title-ii/programs/csp-ira/practice-names
def titles_title_ii_programs_csp_ira_practice_names_search():
    # set the file path
    csp_ira_data = os.path.join(II_CSP_IRA_DATA_PATH, CSP_IRA_PRACTICE_CATEGORIES_DATA_JSON)

    # open file
    with open(csp_ira_data, 'r') as practice_data:
        file_data = practice_data.read()

        # parse file
        data_json = json.loads(file_data, object_pairs_hook=OrderedDict)

        return data_json


# /pdl/titles/title-ii/programs/csp-ira/predicted
def titles_title_ii_programs_csp_ira_predicted_search():
    # set the file path
    csp_ira_data = os.path.join(II_CSP_IRA_DATA_PATH, CSP_IRA_AGGREGATE_DATA_JSON)

    # open file
    with open(csp_ira_data, 'r') as predicted_data:
        file_data = predicted_data.read()

        # parse file
        data_json = json.loads(file_data, object_pairs_hook=OrderedDict)

        return data_json


# /pdl/titles/title-ii/programs/crp/state-distribution
def titles_title_ii_programs_crp_state_distribution_search():
    min_year, max_year = cfg.TITLE_II_START_YEAR, cfg.TITLE_II_END_YEAR
    start_year = request.args.get('start_year', type=int, default=min_year)
    end_year = request.args.get('end_year', type=int, default=max_year)

    program_id = get_program_id(TITLE_II_CRP_PROGRAM_NAME)
    if program_id is None:
        msg = {
            "reason": "No record for the given program name " + TITLE_II_CRP_PROGRAM_NAME,
            "error": "Not found: " + request.url,
        }
        logging.error("CRP: " + json.dumps(msg))
        return rs_handlers.not_found(msg)

    if start_year and end_year and start_year > end_year:
        start_year, end_year = min_year, max_year  # Return all data if invalid range

    if start_year is None:
        start_year = min_year  # Default to earliest available year

    if end_year is None:
        end_year = max_year  # Default to latest available year

    endpoint_response = generate_title_ii_state_distribution_response(program_id, start_year, end_year)

    return endpoint_response


# /pdl/titles/title-ii/programs/crp/summary
def titles_title_ii_programs_crp_summary_search():
    min_year, max_year = cfg.TITLE_II_START_YEAR, cfg.TITLE_II_END_YEAR
    start_year = request.args.get('start_year', type=int, default=min_year)
    end_year = request.args.get('end_year', type=int, default=max_year)

    program_id = get_program_id(TITLE_II_CRP_PROGRAM_NAME)
    if program_id is None:
        msg = {
            "reason": "No record for the given program name " + TITLE_II_CRP_PROGRAM_NAME,
            "error": "Not found: " + request.url,
        }
        logging.error("CRP: " + json.dumps(msg))
        return rs_handlers.not_found(msg)

    if start_year and end_year and start_year > end_year:
        start_year, end_year = min_year, max_year  # Return all data if invalid range

    if start_year is None:
        start_year = min_year  # Default to earliest available year

    if end_year is None:
        end_year = max_year  # Default to latest available year

    endpoint_response = generate_title_ii_summary_response(program_id, start_year, end_year)

    return endpoint_response


# /pdl/titles/title-ii/programs/acep/state-distribution
def titles_title_ii_programs_acep_state_distribution_search():
    min_year, max_year = cfg.TITLE_II_START_YEAR, cfg.TITLE_II_END_YEAR
    start_year = request.args.get('start_year', type=int, default=min_year)
    end_year = request.args.get('end_year', type=int, default=max_year)

    program_id = get_program_id(TITLE_II_ACEP_PROGRAM_NAME)
    if program_id is None:
        msg = {
            "reason": "No record for the given program name " + TITLE_II_ACEP_PROGRAM_NAME,
            "error": "Not found: " + request.url,
        }
        logging.error("ACEP: " + json.dumps(msg))
        return rs_handlers.not_found(msg)

    if start_year and end_year and start_year > end_year:
        start_year, end_year = min_year, max_year  # Return all data if invalid range

    if start_year is None:
        start_year = min_year  # Default to earliest available year

    if end_year is None:
        end_year = max_year  # Default to latest available year

    endpoint_response = generate_title_ii_state_distribution_response(program_id, start_year, end_year)
    return endpoint_response


# /pdl/titles/title-ii/programs/acep/summary
def titles_title_ii_programs_acep_summary_search():
    min_year, max_year = cfg.TITLE_II_START_YEAR, cfg.TITLE_II_END_YEAR
    start_year = request.args.get('start_year', type=int, default=min_year)
    end_year = request.args.get('end_year', type=int, default=max_year)

    program_id = get_program_id(TITLE_II_ACEP_PROGRAM_NAME)
    if program_id is None:
        msg = {
            "reason": "No record for the given program name " + TITLE_II_ACEP_PROGRAM_NAME,
            "error": "Not found: " + request.url,
        }
        logging.error("ACEP: " + json.dumps(msg))
        return rs_handlers.not_found(msg)

    if start_year and end_year and start_year > end_year:
        start_year, end_year = min_year, max_year  # Return all data if invalid range

    if start_year is None:
        start_year = min_year  # Default to earliest available year

    if end_year is None:
        end_year = max_year  # Default to latest available year

    endpoint_response = generate_title_ii_summary_response(program_id, start_year, end_year)
    return endpoint_response


# /pdl/titles/title-ii/programs/rcpp/state-distribution
def titles_title_ii_programs_rcpp_state_distribution_search():
    min_year, max_year = cfg.TITLE_II_START_YEAR, cfg.TITLE_II_END_YEAR
    start_year = request.args.get('start_year', type=int, default=min_year)
    end_year = request.args.get('end_year', type=int, default=max_year)

    program_id = get_program_id(TITLE_II_RCPP_PROGRAM_NAME)
    if program_id is None:
        msg = {
            "reason": "No record for the given program name " + TITLE_II_RCPP_PROGRAM_NAME,
            "error": "Not found: " + request.url,
        }
        logging.error("RCPP: " + json.dumps(msg))
        return rs_handlers.not_found(msg)

    if start_year and end_year and start_year > end_year:
        start_year, end_year = min_year, max_year  # Return all data if invalid range

    if start_year is None:
        start_year = min_year  # Default to earliest available year

    if end_year is None:
        end_year = max_year  # Default to latest available year

    endpoint_response = generate_title_ii_state_distribution_response(program_id, start_year, end_year)
    return endpoint_response


# /pdl/titles/title-ii/programs/rcpp/summary
def titles_title_ii_programs_rcpp_summary_search():
    min_year, max_year = cfg.TITLE_II_START_YEAR, cfg.TITLE_II_END_YEAR
    start_year = request.args.get('start_year', type=int, default=min_year)
    end_year = request.args.get('end_year', type=int, default=max_year)

    program_id = get_program_id(TITLE_II_RCPP_PROGRAM_NAME)
    if program_id is None:
        msg = {
            "reason": "No record for the given program name " + TITLE_II_RCPP_PROGRAM_NAME,
            "error": "Not found: " + request.url,
        }
        logging.error("RCPP: " + json.dumps(msg))
        return rs_handlers.not_found(msg)

    if start_year and end_year and start_year > end_year:
        start_year, end_year = min_year, max_year  # Return all data if invalid range

    if start_year is None:
        start_year = min_year  # Default to earliest available year

    if end_year is None:
        end_year = max_year  # Default to latest available year

    endpoint_response = generate_title_ii_summary_response(program_id, start_year, end_year)

    return endpoint_response

# /pdl/titles/title-ii/proposals/2024/house/eqip/predicted
def titles_title_ii_proposals_2024_house_eqip_predicted_search():
    # set the file path
    house_outlay_data = os.path.join(II_PROPOSALS_2024_HOUSE_EQIP_DATA_PATH, HOUSE_PREDICTED_DATA_JSON)

    # open file
    with open(house_outlay_data, 'r') as predicted_data:
        file_data = predicted_data.read()

        # parse file
        data_json = json.loads(file_data, object_pairs_hook=OrderedDict)

        return data_json


# /pdl/titles/title-ii/proposals/2024/house/eqip/practice-names
def titles_title_ii_proposals_2024_house_eqip_practice_names_search():
    # set the file path
    house_outlay_data = os.path.join(II_PROPOSALS_2024_HOUSE_EQIP_DATA_PATH, HOUSE_PREDICTED_PRACTICE_CATEGORIES_DATA_JSON)

    # open file
    with open(house_outlay_data, 'r') as practice_data:
        file_data = practice_data.read()

        # parse file
        data_json = json.loads(file_data, object_pairs_hook=OrderedDict)

        return data_json


# /pdl/titles/title-xi/programs/crop-insurance/state-distribution
def titles_title_xi_programs_crop_insurance_state_distribution_search():
    program_id = get_program_id(TITLE_XI_CROP_INSURANCE_PROGRAM_NAME)
    if program_id is None:
        msg = {
            "reason": "No record for the given program name " + TITLE_XI_CROP_INSURANCE_PROGRAM_NAME,
            "error": "Not found: " + request.url,
        }
        logging.error("Crop Insurance: " + json.dumps(msg))
        return rs_handlers.not_found(msg)

    min_year, max_year = cfg.CROP_INSURANCE_START_YEAR, cfg.CROP_INSURANCE_END_YEAR
    start_year = request.args.get('start_year', type=int, default=min_year)
    end_year = request.args.get('end_year', type=int, default=max_year)

    if start_year and end_year and start_year > end_year:
        start_year, end_year = min_year, max_year  # Reset to full range if invalid

    if start_year is None:
        start_year = min_year  # Default to the earliest available year

    if end_year is None:
        end_year = max_year  # Default to latest available year

    endpoint_response = generate_title_xi_state_distribution_response(program_id, start_year, end_year)
    return endpoint_response

# /pdl/titles/title-xi/programs/crop-insurance/county-distribution
def titles_title_xi_programs_crop_insurance_county_distribution_search():
    program_id = get_program_id(TITLE_XI_CROP_INSURANCE_PROGRAM_NAME)
    if program_id is None:
        msg = {
            "reason": "No record for the given program name " + TITLE_XI_CROP_INSURANCE_PROGRAM_NAME,
            "error": "Not found: " + request.url,
        }
        logging.error("Crop Insurance: " + json.dumps(msg))
        return rs_handlers.not_found(msg)

    min_year, max_year = cfg.CROP_INSURANCE_START_YEAR, cfg.CROP_INSURANCE_END_YEAR
    start_year = request.args.get('start_year', type=int, default=min_year)
    end_year = request.args.get('end_year', type=int, default=max_year)

    # new query params:
    years = request.args.getlist("year", type=int)
    years = sorted(set(years)) if years else None
    commodity_names = request.args.getlist("commodityName")
    list_commodities_param = str(request.args.get("listCommodities", default=False)).lower()
    if list_commodities_param == "true":
        list_commodities = True
    else:
        list_commodities = False

    if start_year and end_year and start_year > end_year:
        start_year, end_year = min_year, max_year  # Reset to full range if invalid

    if start_year is None:
        start_year = min_year  # Default to the earliest available year

    if end_year is None:
        end_year = max_year  # Default to latest available year

    endpoint_response = generate_title_xi_county_distribution_response(
        program_id,
        start_year,
        end_year,
        years=years,
        commodity_names=commodity_names,
        list_commodities=list_commodities,
    )
    return endpoint_response

def handle_commodities_not_listed(commodities, skip_handle_commodities_not_listed):
    listed_commodities = set(cfg.COMMODITIES) - {
        "Commodities Not Listed"
    }

    aggregation_keys = [
        "totalIndemnitiesInDollars",
        "totalPremiumInDollars",
        "totalPremiumSubsidyInDollars",
        "totalFarmerPaidPremiumInDollars",
        "totalNetFarmerBenefitInDollars",
        "totalPoliciesEarningPremium",
        "totalLiabilitiesInDollars",
        "totalInsuredAreaInAcres",
    ]

    commodities_not_listed = {
        "commodityName": "Commodities Not Listed",
        **{key: 0 for key in aggregation_keys},
        "lossRatio": 0,
    }

    filtered_commodities = []

    for commodity in commodities:
        if commodity["commodityName"] in listed_commodities:
            premium = commodity["totalPremiumInDollars"]

            commodity["lossRatio"] = (
                round(
                    commodity["totalIndemnitiesInDollars"] / premium,
                    3,
                )
                if premium
                else 0
            )

            filtered_commodities.append(commodity)

        elif not skip_handle_commodities_not_listed:
            for key in aggregation_keys:
                commodities_not_listed[key] += commodity[key]

    if not skip_handle_commodities_not_listed:
        premium = commodities_not_listed["totalPremiumInDollars"]

        commodities_not_listed["lossRatio"] = (
            round(
                commodities_not_listed[
                    "totalIndemnitiesInDollars"
                ] / premium,
                3,
            )
            if premium
            else 0
        )

        filtered_commodities.append(commodities_not_listed)

    filtered_commodities.sort(
        key=lambda x: (
            x["commodityName"] == "Commodities Not Listed",
            x["commodityName"],
        )
    )

    return filtered_commodities

def generate_title_xi_county_distribution_response(
    program_id,
    start_year,
    end_year,
    years=None,
    commodity_names=None,
    list_commodities=False
):
    session = Session()

    if years:
        years = sorted(set(years))
        year_filter = PaymentByCounty.year.in_(years)
        num_years = len(years)
    else:
        year_filter = PaymentByCounty.year.between(start_year, end_year)
        num_years = end_year - start_year + 1


    query = session.query(
        PaymentByCounty.county_fips_code.label("county_fips"),
        County.state_code.label("state_code"),
        County.name.label("county_name"),
        PaymentByCounty.year.label("year"),

        PaymentByCounty.base_acres.label("base_acres"),
        PaymentByCounty.premium_policy_count.label("premium_policy_count"),
        PaymentByCounty.liability_amount.label("liability_amount"),
        PaymentByCounty.premium_amount.label("premium_amount"),
        PaymentByCounty.premium_subsidy_amount.label("premium_subsidy_amount"),
        PaymentByCounty.indemnity_amount.label("indemnity_amount"),
        PaymentByCounty.farmer_premium_amount.label("farmer_premium_amount"),
        PaymentByCounty.loss_ratio.label("loss_ratio"),
        PaymentByCounty.net_farmer_benefit_amount.label("net_farmer_benefit_amount"),
        Commodity.name.label("commodity_name")
    ).outerjoin(
        County,
        PaymentByCounty.county_fips_code == County.fips_code
    ).join(
        Commodity,
        PaymentByCounty.commodity_code == Commodity.code
    ).filter(
        PaymentByCounty.program_id == program_id,
        year_filter
    )
    skip_handle_commodities_not_listed = False
    if commodity_names:
        query = query.filter(Commodity.name.in_(commodity_names))
        skip_handle_commodities_not_listed = True

    rows = query.all()
    # county-level data by year:
    year_dict = defaultdict(dict)

    commodity_map = defaultdict(lambda: defaultdict(lambda: {
        "commodityName": "",
        "totalIndemnitiesInDollars": 0,
        "totalPremiumInDollars": 0,
        "totalPremiumSubsidyInDollars": 0,
        "totalFarmerPaidPremiumInDollars": 0,
        "totalNetFarmerBenefitInDollars": 0,
        "totalPoliciesEarningPremium": 0,
        "totalLiabilitiesInDollars": 0,
        "totalInsuredAreaInAcres": 0,
        "lossRatio": 0
    }))

    for r in rows:
        county_fips = r.county_fips
        year = str(r.year)

        if county_fips not in year_dict[year]:
            year_dict[year][county_fips] = {
                "countyFips": county_fips,
                "stateFips": county_fips[:2],
                "state": r.state_code,
                "countyName": r.county_name,
                "totalIndemnitiesInDollars": 0,
                "totalPremiumInDollars": 0,
                "totalPremiumSubsidyInDollars": 0,
                "totalFarmerPaidPremiumInDollars": 0,
                "totalNetFarmerBenefitInDollars": 0,
                "totalPoliciesEarningPremium": 0,
                "totalLiabilitiesInDollars": 0,
                "totalInsuredAreaInAcres": 0,
                "commodities": [] if list_commodities else None,
                "_commodity_map": defaultdict(lambda: {
                    "commodityName": "",
                    "totalIndemnitiesInDollars": 0,
                    "totalPremiumInDollars": 0,
                    "totalPremiumSubsidyInDollars": 0,
                    "totalFarmerPaidPremiumInDollars": 0,
                    "totalNetFarmerBenefitInDollars": 0,
                    "totalPoliciesEarningPremium": 0,
                    "totalLiabilitiesInDollars": 0,
                    "totalInsuredAreaInAcres": 0,
                    "lossRatio": 0
                })
            }

        county = year_dict[year][county_fips]

        # COUNTY LEVEL
        county["totalIndemnitiesInDollars"] += r.indemnity_amount
        county["totalPremiumInDollars"] += r.premium_amount
        county["totalPremiumSubsidyInDollars"] += r.premium_subsidy_amount
        county["totalFarmerPaidPremiumInDollars"] += r.farmer_premium_amount
        county["totalNetFarmerBenefitInDollars"] += r.net_farmer_benefit_amount
        county["totalPoliciesEarningPremium"] += r.premium_policy_count
        county["totalLiabilitiesInDollars"] += r.liability_amount
        county["totalInsuredAreaInAcres"] += r.base_acres

        # COMMODITIES
        if list_commodities:
            c = commodity_map[county_fips][r.commodity_name]

            c["commodityName"] = r.commodity_name
            c["totalIndemnitiesInDollars"] += r.indemnity_amount
            c["totalPremiumInDollars"] += r.premium_amount
            c["totalPremiumSubsidyInDollars"] += r.premium_subsidy_amount
            c["totalFarmerPaidPremiumInDollars"] += r.farmer_premium_amount
            c["totalNetFarmerBenefitInDollars"] += r.net_farmer_benefit_amount
            c["totalPoliciesEarningPremium"] += r.premium_policy_count
            c["totalLiabilitiesInDollars"] += r.liability_amount
            c["totalInsuredAreaInAcres"] += r.base_acres

            commodity = county["_commodity_map"][r.commodity_name]
            commodity["commodityName"] = r.commodity_name
            commodity["totalIndemnitiesInDollars"] += r.indemnity_amount
            commodity["totalPremiumInDollars"] += r.premium_amount
            commodity["totalPremiumSubsidyInDollars"] += r.premium_subsidy_amount
            commodity["totalFarmerPaidPremiumInDollars"] += r.farmer_premium_amount
            commodity["totalNetFarmerBenefitInDollars"] += r.net_farmer_benefit_amount
            commodity["totalPoliciesEarningPremium"] += r.premium_policy_count
            commodity["totalLiabilitiesInDollars"] += r.liability_amount
            commodity["totalInsuredAreaInAcres"] += r.base_acres

    county_aggregate_dict = defaultdict(lambda: {
        'countyFips': '',
        'stateFips': '',
        'state': '',
        'countyName': '',
        'totalIndemnitiesInDollars': 0,
        'totalPremiumInDollars': 0,
        'totalPremiumSubsidyInDollars': 0,
        'totalFarmerPaidPremiumInDollars': 0,
        'totalNetFarmerBenefitInDollars': 0,
        'totalPoliciesEarningPremium': 0,
        'totalLiabilitiesInDollars': 0,
        'totalInsuredAreaInAcres': 0,
        'averageLiabilitiesInDollars': 0,
        'averageInsuredAreaInAcres': 0,
        'lossRatio': 0
    })

    for year, counties in year_dict.items():
        for r in counties.values():
            fips = r["countyFips"]
            c = county_aggregate_dict[fips]

            c["countyFips"] = r["countyFips"]
            c["stateFips"] = r["stateFips"]
            c["state"] = r["state"]
            c["countyName"] = r["countyName"]

            c["totalIndemnitiesInDollars"] += r["totalIndemnitiesInDollars"]
            c["totalPremiumInDollars"] += r["totalPremiumInDollars"]
            c["totalPremiumSubsidyInDollars"] += r["totalPremiumSubsidyInDollars"]
            c["totalFarmerPaidPremiumInDollars"] += r["totalFarmerPaidPremiumInDollars"]
            c["totalNetFarmerBenefitInDollars"] += r["totalNetFarmerBenefitInDollars"]
            c["totalPoliciesEarningPremium"] += r["totalPoliciesEarningPremium"]
            c["totalLiabilitiesInDollars"] += r["totalLiabilitiesInDollars"]
            c["totalInsuredAreaInAcres"] += r["totalInsuredAreaInAcres"]

            if list_commodities:
                c["commodities"] = list(commodity_map[fips].values())

    program_response_dict = defaultdict(list)

    final_output = []

    for c in county_aggregate_dict.values():
        c["averageLiabilitiesInDollars"] = round(
            c["totalLiabilitiesInDollars"] / num_years
        )
        c["averageInsuredAreaInAcres"] = round(
            c["totalInsuredAreaInAcres"] / num_years
        )
        c["lossRatio"] = (
            round(c["totalIndemnitiesInDollars"] / c["totalPremiumInDollars"], 3)
            if c["totalPremiumInDollars"] else 0
        )

        if list_commodities and c["commodities"]:
            c["commodities"] = handle_commodities_not_listed(
                c["commodities"], skip_handle_commodities_not_listed
            )

        final_output.append(c)

    final_output = sorted(
        final_output,
        key=lambda x: x["totalIndemnitiesInDollars"],
        reverse=True
    )

    if years:
        for year, counties in year_dict.items():
            final_output = []

            for c in counties.values():
                c["averageLiabilitiesInDollars"] = c["totalLiabilitiesInDollars"]
                c["averageInsuredAreaInAcres"] = c["totalInsuredAreaInAcres"]
                c["lossRatio"] = (
                    round(
                        c["totalIndemnitiesInDollars"] /
                        c["totalPremiumInDollars"],
                        3
                    )
                    if c["totalPremiumInDollars"] else 0
                )

                if list_commodities:
                    c["commodities"] = handle_commodities_not_listed(
                        c["_commodity_map"].values(), skip_handle_commodities_not_listed
                    )

                c.pop("_commodity_map", None)

                final_output.append(c)

            final_output = sorted(
                final_output,
                key=lambda x: x["totalIndemnitiesInDollars"],
                reverse=True
            )

            program_response_dict[year] = final_output
            if len(years) > 1:
                selected_years = defaultdict(lambda: {
                    "countyFips": "",
                    "stateFips": "",
                    "state": "",
                    "countyName": "",
                    "totalIndemnitiesInDollars": 0,
                    "totalPremiumInDollars": 0,
                    "totalPremiumSubsidyInDollars": 0,
                    "totalFarmerPaidPremiumInDollars": 0,
                    "totalNetFarmerBenefitInDollars": 0,
                    "totalPoliciesEarningPremium": 0,
                    "totalLiabilitiesInDollars": 0,
                    "totalInsuredAreaInAcres": 0,
                    "averageLiabilitiesInDollars": 0,
                    "averageInsuredAreaInAcres": 0,
                    "lossRatio": 0,
                    "commodities": {}
                })

                for year in years:
                    year = str(year)

                    for county in program_response_dict[year]:
                        c = selected_years[county["countyFips"]]

                        c["countyFips"] = county["countyFips"]
                        c["stateFips"] = county["stateFips"]
                        c["state"] = county["state"]
                        c["countyName"] = county["countyName"]

                        c["totalIndemnitiesInDollars"] += county["totalIndemnitiesInDollars"]
                        c["totalPremiumInDollars"] += county["totalPremiumInDollars"]
                        c["totalPremiumSubsidyInDollars"] += county["totalPremiumSubsidyInDollars"]
                        c["totalFarmerPaidPremiumInDollars"] += county["totalFarmerPaidPremiumInDollars"]
                        c["totalNetFarmerBenefitInDollars"] += county["totalNetFarmerBenefitInDollars"]
                        c["totalPoliciesEarningPremium"] += county["totalPoliciesEarningPremium"]
                        c["totalLiabilitiesInDollars"] += county["totalLiabilitiesInDollars"]
                        c["totalInsuredAreaInAcres"] += county["totalInsuredAreaInAcres"]

                        if list_commodities and county["commodities"]:
                            listed_commodities = set(cfg.COMMODITIES) - {"Commodities Not Listed"}

                            for commodity in county["commodities"]:
                                commodity_name = commodity["commodityName"]

                                if commodity_name in listed_commodities:
                                    if commodity_name not in c["commodities"]:
                                        c["commodities"][commodity_name] = {
                                            "commodityName": commodity_name,
                                            "totalIndemnitiesInDollars": 0,
                                            "totalPremiumInDollars": 0,
                                            "totalPremiumSubsidyInDollars": 0,
                                            "totalFarmerPaidPremiumInDollars": 0,
                                            "totalNetFarmerBenefitInDollars": 0,
                                            "totalPoliciesEarningPremium": 0,
                                            "totalLiabilitiesInDollars": 0,
                                            "totalInsuredAreaInAcres": 0,
                                            "lossRatio": 0,
                                        }

                                    selected_commodity = c["commodities"][commodity_name]

                                    for key in [
                                        "totalIndemnitiesInDollars",
                                        "totalPremiumInDollars",
                                        "totalPremiumSubsidyInDollars",
                                        "totalFarmerPaidPremiumInDollars",
                                        "totalNetFarmerBenefitInDollars",
                                        "totalPoliciesEarningPremium",
                                        "totalLiabilitiesInDollars",
                                        "totalInsuredAreaInAcres",
                                    ]:
                                        selected_commodity[key] += commodity[key]
                                else:
                                    if "Commodities Not Listed" not in c["commodities"]:
                                        c["commodities"]["Commodities Not Listed"] = {
                                            "commodityName": "Commodities Not Listed",
                                            "totalIndemnitiesInDollars": 0,
                                            "totalPremiumInDollars": 0,
                                            "totalPremiumSubsidyInDollars": 0,
                                            "totalFarmerPaidPremiumInDollars": 0,
                                            "totalNetFarmerBenefitInDollars": 0,
                                            "totalPoliciesEarningPremium": 0,
                                            "totalLiabilitiesInDollars": 0,
                                            "totalInsuredAreaInAcres": 0,
                                            "lossRatio": 0,
                                        }

                                    commodities_not_listed = c["commodities"]["Commodities Not Listed"]

                                    for key in [
                                        "totalIndemnitiesInDollars",
                                        "totalPremiumInDollars",
                                        "totalPremiumSubsidyInDollars",
                                        "totalFarmerPaidPremiumInDollars",
                                        "totalNetFarmerBenefitInDollars",
                                        "totalPoliciesEarningPremium",
                                        "totalLiabilitiesInDollars",
                                        "totalInsuredAreaInAcres",
                                    ]:
                                        commodities_not_listed[key] += commodity[key]

                selected_output = []

                for c in selected_years.values():
                    c["averageLiabilitiesInDollars"] = round(
                        c["totalLiabilitiesInDollars"] / len(years)
                    )

                    c["averageInsuredAreaInAcres"] = round(
                        c["totalInsuredAreaInAcres"] / len(years)
                    )

                    c["lossRatio"] = (
                        round(
                            c["totalIndemnitiesInDollars"] /
                            c["totalPremiumInDollars"],
                            3
                        )
                        if c["totalPremiumInDollars"] else 0
                    )

                    if list_commodities:
                        commodities = list(c["commodities"].values())

                        for commodity in commodities:
                            premium = commodity["totalPremiumInDollars"]

                            commodity["lossRatio"] = (
                                round(
                                    commodity["totalIndemnitiesInDollars"] / premium,
                                    3
                                )
                                if premium else 0
                            )

                        commodities.sort(
                        key=lambda x: (
                            x["commodityName"] == "Commodities Not Listed",
                            x["commodityName"],
                        )
                    )

                        c["commodities"] = commodities
                    else:
                        c["commodities"] = None

                    selected_output.append(c)

                selected_output.sort(
                    key=lambda x: x["totalIndemnitiesInDollars"],
                    reverse=True
                )

                program_response_dict["selectedYears"] = selected_output
    else:
        program_response_dict[f"{start_year}-{end_year}"] = final_output


    return program_response_dict

# /pdl/titles/title-xi/programs/crop-insurance/summary
def titles_title_xi_programs_crop_insurance_summary_search():
    program_id = get_program_id(TITLE_XI_CROP_INSURANCE_PROGRAM_NAME)
    if program_id is None:
        msg = {
            "reason": "No record for the given program name " + TITLE_XI_CROP_INSURANCE_PROGRAM_NAME,
            "error": "Not found: " + request.url,
        }
        logging.error("Crop Insurance: " + json.dumps(msg))
        return rs_handlers.not_found(msg)

    min_year, max_year = cfg.CROP_INSURANCE_START_YEAR, cfg.CROP_INSURANCE_END_YEAR
    start_year = request.args.get('start_year', type=int, default=min_year)
    end_year = request.args.get('end_year', type=int, default=max_year)

    if start_year and end_year and start_year > end_year:
        start_year, end_year = min_year, max_year  # Reset to full range if invalid

    if start_year is None:
        start_year = min_year  # Default to the earliest available year

    if end_year is None:
        end_year = max_year  # Default to latest available year

    endpoint_response = generate_title_xi_summary_response(program_id, start_year, end_year)
    return endpoint_response

# /pdl/titles/title-iv/programs/snap/state-distribution
def titles_title_iv_programs_snap_state_distribution_search():
    program_id = get_program_id(TITLE_IV_SNAP_PROGRAM_NAME)
    if program_id is None:
        msg = {
            "reason": "No record for the given program name " + TITLE_IV_SNAP_PROGRAM_NAME,
            "error": "Not found: " + request.url,
        }
        logging.error("SNAP: " + json.dumps(msg))
        return rs_handlers.not_found(msg)

    min_year, max_year = cfg.SNAP_START_YEAR, cfg.SNAP_END_YEAR
    start_year = request.args.get('start_year', type=int, default=min_year)
    end_year = request.args.get('end_year', type=int, default=max_year)

    if start_year and end_year and start_year > end_year:
        start_year, end_year = min_year, max_year  # Reset to full range if invalid

    if start_year is None:
        start_year = min_year  # Default to earliest available year

    if end_year is None:
        end_year = max_year  # Default to latest available year

    endpoint_response = generate_title_iv_state_distribution_response(program_id, start_year, end_year)
    return endpoint_response

# /pdl/titles/title-iv/programs/snap/summary
def titles_title_iv_programs_snap_summary_search():
    program_id = get_program_id(TITLE_IV_SNAP_PROGRAM_NAME)
    if program_id is None:
        msg = {
            "reason": "No record for the given program name " + TITLE_IV_SNAP_PROGRAM_NAME,
            "error": "Not found: " + request.url,
        }
        logging.error("SNAP: " + json.dumps(msg))
        return rs_handlers.not_found(msg)

    min_year, max_year = cfg.SNAP_START_YEAR, cfg.SNAP_END_YEAR
    start_year = request.args.get('start_year', type=int, default=min_year)
    end_year = request.args.get('end_year', type=int, default=max_year)

    if start_year and end_year and start_year > end_year:
        start_year, end_year = min_year, max_year  # Reset to full range if invalid

    if start_year is None:
        start_year = min_year  # Default to earliest available year

    if end_year is None:
        end_year = max_year  # Default to latest available year

    endpoint_response = generate_title_iv_summary_response(program_id, start_year, end_year)
    return endpoint_response

# construct state
def construct_state_result(state):
    result = {
        "val": state.state_fips,
        "id": state.state_code
    }

    return result


# construct statecode
def construct_statecode_result(state):
    result = {
        "code": state.state_code,
        "name": state.state_name
    }

    return result


# construct summary
def construct_summary_result(summary):
    result = {
        "Title": summary.title,
        "State": summary.state,
        "Fiscal Year": summary.fiscal_year,
        "Amount": summary.amount
    }

    return result


def get_title_id(title_name):
    session = Session()
    title = session.query(Title).filter_by(name=title_name).first()
    if title is None:
        return None
    return title.id


def get_subtitle_id(subtitle_name):
    session = Session()
    subtitle = session.query(Subtitle).filter_by(name=subtitle_name).first()
    if subtitle is None:
        return None
    return subtitle.id


def get_program_id(program_name):
    session = Session()
    program = session.query(Program).filter_by(name=program_name).first()
    if program is None:
        return None
    return program.id


def generate_allprograms_response(start_year, end_year):
    session = Session()

    try:
        # Building the SQL query dynamically
        year_columns = []

        for year in range(start_year, end_year + 1):
            year_columns.append(f"""
            SUM(CASE WHEN t.name = 'Title I: Commodities' AND p.year = {year} THEN p.payment ELSE 0 END) AS "Title I {year}",
            SUM(CASE WHEN t.name = 'Title II: Conservation' AND p.year = {year} AND (sub_program_id IN (SELECT id FROM pdl.sub_programs WHERE pdl.sub_programs.name = 'Total CRP') OR sub_program_id IS NULL) THEN p.payment ELSE 0 END) AS "Title II {year}",
            SUM(CASE WHEN t.name = 'Title IV: Nutrition' AND p.year = {year} THEN p.payment ELSE 0 END) AS "SNAP {year}",
            SUM(CASE WHEN t.name = 'Title IX: Crop Insurance' AND p.year = {year} THEN p.net_farmer_benefit_amount ELSE 0 END) AS "Crop Insurance {year}",
            SUM(CASE WHEN p.year = {year} AND (sub_program_id IN (SELECT id FROM pdl.sub_programs WHERE pdl.sub_programs.name IN ('Total CRP', 'Agriculture Risk Coverage County Option (ARC-CO)', 'Agriculture Risk Coverage Individual Coverage (ARC-IC)')) OR sub_program_id IS NULL) THEN COALESCE(p.payment, 0) + COALESCE(p.net_farmer_benefit_amount, 0) ELSE 0 END) AS "{year} All Programs Total"
            """)

        # Add the totals for each program and the overall total
        totals = f"""
        SUM(CASE WHEN t.name = 'Title I: Commodities' AND p.year BETWEEN {start_year} AND {end_year} THEN p.payment ELSE 0 END) AS "Title I Total",
        SUM(CASE WHEN t.name = 'Title II: Conservation' AND p.year BETWEEN {start_year} AND {end_year} AND (sub_program_id IN (SELECT id FROM pdl.sub_programs WHERE pdl.sub_programs.name = 'Total CRP') OR sub_program_id IS NULL) THEN p.payment ELSE 0 END) AS "Title II Total",
        SUM(CASE WHEN t.name = 'Title IV: Nutrition' AND p.year BETWEEN {start_year} AND {end_year} THEN p.payment ELSE 0 END) AS "SNAP Total",
        SUM(CASE WHEN t.name = 'Title IX: Crop Insurance' AND p.year BETWEEN {start_year} AND {end_year} THEN p.net_farmer_benefit_amount ELSE 0 END) AS "Crop Insurance Total",
        SUM(CASE WHEN (sub_program_id IN (SELECT id FROM pdl.sub_programs WHERE pdl.sub_programs.name IN ('Total CRP', 'Agriculture Risk Coverage County Option (ARC-CO)', 'Agriculture Risk Coverage Individual Coverage (ARC-IC)')) OR sub_program_id IS NULL) THEN COALESCE(p.payment, 0) + COALESCE(p.net_farmer_benefit_amount, 0) ELSE 0 END) AS "{str(start_year)}-{str(end_year)} All Programs Total"
        """

        # Combine the query of non-dynamic part
        sql_query = f"""
        SELECT
            p.state_code AS "State",
            {','.join(year_columns)},
            {totals}
        FROM
            pdl.payments p
        JOIN
            pdl.titles t ON p.title_id = t.id
        GROUP BY
            p.state_code
        ORDER BY
            p.state_code;
        """

        result = session.execute(text(sql_query))

        columns = result.keys()

        state_data = []
        total_row = {"State": "Total"}
        start_to_end_years_total_key = str(start_year) + "-" + str(end_year) + " All Programs Total"

        # Initialize total_row with zero values for all keys in the desired order
        for year in range(start_year, end_year + 1):
            total_row[f"Title I {year}"] = 0
        total_row["Title I Total"] = 0

        for year in range(start_year, end_year + 1):
            total_row[f"Title II {year}"] = 0
        total_row["Title II Total"] = 0

        for year in range(start_year, end_year + 1):
            total_row[f"Crop Insurance {year}"] = 0
        total_row["Crop Insurance Total"] = 0

        for year in range(start_year, end_year + 1):
            total_row[f"SNAP {year}"] = 0
        total_row["SNAP Total"] = 0

        for year in range(start_year, end_year + 1):
            total_row[f"{year} All Programs Total"] = 0
        total_row[start_to_end_years_total_key] = 0

        for row in result:
            result_dict = dict(zip(columns, row))  # Using zip() to match columns with their values

            # Initialize the formatted result with the state
            formatted_result = {
                "State": result_dict.get("State")
            }

            # Add Title I data for all years in the correct order
            for year in range(start_year, end_year + 1):
                value = result_dict.get(f"Title I {year}", 0)
                formatted_result[f"Title I {year}"] = value
                total_row[f"Title I {year}"] += value

            # Add Title I Total
            formatted_result["Title I Total"] = result_dict.get("Title I Total", 0)
            total_row["Title I Total"] += formatted_result["Title I Total"]

            # Add Title II data for all years
            for year in range(start_year, end_year + 1):
                value = result_dict.get(f"Title II {year}", 0)
                formatted_result[f"Title II {year}"] = value
                total_row[f"Title II {year}"] += value

            # Add Title II Total
            formatted_result["Title II Total"] = result_dict.get("Title II Total", 0)
            total_row["Title II Total"] += formatted_result["Title II Total"]

            # Add Crop Insurance data for all years
            for year in range(start_year, end_year + 1):
                value = result_dict.get(f"Crop Insurance {year}", 0)
                formatted_result[f"Crop Insurance {year}"] = value
                total_row[f"Crop Insurance {year}"] += value

            # Add Crop Insurance Total
            formatted_result["Crop Insurance Total"] = result_dict.get("Crop Insurance Total", 0)
            total_row["Crop Insurance Total"] += formatted_result["Crop Insurance Total"]

            # Add SNAP data for all years
            for year in range(start_year, end_year + 1):
                value = result_dict.get(f"SNAP {year}", 0)
                formatted_result[f"SNAP {year}"] = value
                total_row[f"SNAP {year}"] += value

            # Add SNAP Total
            formatted_result["SNAP Total"] = result_dict.get("SNAP Total", 0)
            total_row["SNAP Total"] += formatted_result["SNAP Total"]

            # Add the all programs total for each year
            for year in range(start_year, end_year + 1):
                value = result_dict.get(f"{year} All Programs Total", 0)
                formatted_result[f"{year} All Programs Total"] = value
                total_row[f"{year} All Programs Total"] += value

            # Add the final total for all programs between the years
            formatted_result[start_to_end_years_total_key] = result_dict.get(start_to_end_years_total_key, 0)

            # Append the formatted result to the state data
            state_data.append(formatted_result)

        # Add the final total for all programs between the years
        for year in range(start_year, end_year + 1):
            total_row[start_to_end_years_total_key] += total_row[f"{year} All Programs Total"]

        # Append the total row at the end of state data
        state_data.append(total_row)

        return state_data

    except Exception as e:
        logging.error(f"Error occurred: {str(e)}")
        return {"error": str(e)}

    finally:
        session.close()


def generate_summary_response(start_year, end_year):
    session = Session()

    try:
        # Generate dynamic SQL query to fetch the summary, ensuring sums are correctly applied
        query = f"""
        SELECT
            t.name AS "Title",
            p.state_code AS "State",
            p.year AS "Fiscal Year",
            SUM(COALESCE(p.payment, 0) + COALESCE(p.net_farmer_benefit_amount, 0)) AS "Amount",
            SUM(COALESCE(p.recipient_count, 0)) AS "Average Monthly Participation"
        FROM
            pdl.payments p
        JOIN
            pdl.titles t ON p.title_id = t.id
        LEFT JOIN
            pdl.sub_programs sp ON p.sub_program_id = sp.id
        WHERE
            p.year BETWEEN {start_year} AND {end_year}
            AND (sp.name IN ('Total CRP', 'Agriculture Risk Coverage County Option (ARC-CO)', 'Agriculture Risk Coverage Individual Coverage (ARC-IC)') OR p.sub_program_id IS NULL)
        GROUP BY
            t.name, p.state_code, p.year
        ORDER BY
            CASE
                WHEN t.name = 'Title I: Commodities' THEN 1
                WHEN t.name = 'Title II: Conservation' THEN 2
                WHEN t.name = 'Title IX: Crop Insurance' THEN 3
                WHEN t.name = 'Title IV: Nutrition' THEN 4
            END,
            p.year,
            p.state_code;
        """

        # Execute the query
        result = session.execute(text(query))

        # Fetch column names from the result set
        columns = result.keys()

        # Map titles to desired names
        title_mapping = {
            "Title IV: Nutrition": "Supplemental Nutrition Assistance Program (SNAP)",
            "Title IX: Crop Insurance": "Crop Insurance"
        }

        # Process the result into a dictionary format
        summary_data = []
        for row in result:
            result_dict = dict(zip(columns, row))  # Using zip() to match columns with their values

            # Get the title and apply the mapping if it exists
            title = result_dict.get("Title")
            mapped_title = title_mapping.get(title, title)

            # Format each entry in the desired summary structure, using `recipient_count` for Average Monthly Participation
            formatted_entry = {
                "Title": mapped_title,
                "State": result_dict.get("State"),
                "Fiscal Year": result_dict.get("Fiscal Year"),
                "Amount": result_dict.get("Amount"),
                "Average Monthly Participation": result_dict.get("Average Monthly Participation") if result_dict.get("Average Monthly Participation") else ""
            }

            # Append the formatted entry to the summary data
            summary_data.append(formatted_entry)

        # Return the formatted summary data as JSON
        return summary_data

    except Exception as e:
        # Log any errors that occur
        logging.error(f"Error occurred: {str(e)}")
        return {"error": str(e)}

    finally:
        # Close the session
        session.close()


def generate_title_iv_state_distribution_response(program_id, start_year, end_year):
    session = Session()

    # construct the query
    program_query = session.query(
        Payment.state_code.label('state'),
        Program.name.label('programName'),
        Payment.year.label('year'),
        Payment.payment.label('totalPaymentInDollars'),
        Payment.recipient_count.label('totalRecipientCount')
    ).join(
        Program, Payment.program_id == Program.id
    ).filter(
        Payment.program_id == program_id,
        Payment.year.between(start_year, end_year)
    )

    # execute the query
    program_result = program_query.all()

    # create dictionaries
    program_response_dict = defaultdict(list)
    year_dict = defaultdict(list)
    total_national_payment_dict = defaultdict(float)
    total_national_average_monthly_participation_dict = defaultdict(int)

    # aggregate data
    for record in program_result:
        year = str(record[2])
        state = record[0]
        payment = record[3]
        recipient_count = record[4]

        year_dict[year].append({
            'state': state,
            'totalPaymentInDollars': payment,
            'averageMonthlyParticipation': recipient_count
        })

        # update total national payment and count for the year
        total_national_payment_dict[year] += payment
        total_national_average_monthly_participation_dict[year] += recipient_count

    # create output response dictionary
    for year, data in year_dict.items():
        program_response_dict[year] = []
        for item in data:
            state = item['state']
            total_payment = item['totalPaymentInDollars']
            average_participation = item['averageMonthlyParticipation']

            total_payment_percentage = (total_payment / total_national_payment_dict[year]) * 100
            average_participation_percentage = (average_participation / total_national_average_monthly_participation_dict[year]) * 100

            program_response_dict[year].append({
                'state': state,
                'totalPaymentInDollars': total_payment,
                'totalPaymentInPercentageNationwide': round(total_payment_percentage, 2),
                'averageMonthlyParticipation': average_participation,
                'averageMonthlyParticipationInPercentageNationwide': round(average_participation_percentage, 2)
            })

        # sort states by decreasing order of total payment in dollars
        program_response_dict[year] = \
            sorted(program_response_dict[year], key=lambda x: x['totalPaymentInDollars'], reverse=True)

    # calculate total payment and average monthly participation for each state across all years
    state_total_data = defaultdict(lambda: {'totalPaymentInDollars': 0, 'averageMonthlyParticipation': 0})

    for year, data in year_dict.items():
        for item in data:
            state = item['state']
            total_payment = item['totalPaymentInDollars']
            average_participation = item['averageMonthlyParticipation']

            state_total_data[state]['totalPaymentInDollars'] += total_payment
            state_total_data[state]['averageMonthlyParticipation'] += average_participation

    # calculate the sum of total national payment and count for all years
    total_national_payment = sum(total_national_payment_dict.values())
    national_average_monthly_participation_across_years = (sum(total_national_average_monthly_participation_dict.values()))/(end_year - start_year + 1)

    # add the total data for each state to the program_response_dict
    total_states_data = []
    for state, total_data in state_total_data.items():
        total_payment = total_data['totalPaymentInDollars']
        average_monthly_participation = total_data['averageMonthlyParticipation']/(end_year - start_year + 1)

        #  calculate percentage using the total national payment and count across all years
        total_payment_percentage = (total_payment / total_national_payment) * 100
        average_monthly_participation_percentage = (average_monthly_participation / national_average_monthly_participation_across_years) * 100

        # append total data for each state to the list
        total_states_data.append({
            'state': state,
            'totalPaymentInDollars': total_payment,
            'totalPaymentInPercentageNationwide': round(total_payment_percentage, 2),
            'averageMonthlyParticipation': round(average_monthly_participation),
            'averageMonthlyParticipationInPercentageNationwide': round(average_monthly_participation_percentage, 2)
        })

    # Sort the total states data by decreasing order of total payment in dollars
    total_states_data = sorted(total_states_data, key=lambda x: x['totalPaymentInDollars'], reverse=True)

    # Add the total states data to the program_response_dict under the key 'TotalStates'
    program_response_dict[str(start_year) + '-' + str(end_year)] = total_states_data

    return program_response_dict

def generate_title_iv_summary_response(program_id, start_year, end_year):
    session = Session()

    # Construct the query
    program_query = session.query(
        func.avg(Payment.recipient_count).label('averageMonthlyRecipientCount'),
        func.sum(Payment.payment).label('totalPaymentInDollars')
    ).join(
        Program, Payment.program_id == Program.id
    ).filter(
        Payment.program_id == program_id,
        Payment.year.between(start_year, end_year)
    )

    # execute the query
    result = program_query.first()

    # aggregate dictionary for summing
    aggregate_dict = {
        'totalPaymentInDollars': round(result.totalPaymentInDollars, 2),
        'averageMonthlyParticipation': round(result.averageMonthlyRecipientCount, 2)
    }

    return aggregate_dict

def generate_title_i_total_state_distribution_response(title_id, start_year, end_year):
    session = Session()

    # construct the query
    program_query = session.query(
        Payment.state_code.label('state'),
        Subtitle.name.label('subtitleName'),
        Payment.year.label('year'),
        Payment.payment.label('totalPaymentInDollars'),
        Payment.recipient_count.label('totalRecipientCount')).join(
        Subtitle, Payment.subtitle_id == Subtitle.id).filter(
        Payment.title_id == title_id,
        Payment.year.between(start_year, end_year)
    )

    # execute the query
    result = program_query.all()

    # create a nested dictionary to store data by year and state
    data_by_year_and_state = defaultdict(
        lambda: defaultdict(lambda: {'totalPaymentInDollars': 0, 'totalRecipientCount': 0}))
    all_years_summary = defaultdict(lambda: {'totalPaymentInDollars': 0, 'totalRecipientCount': 0})

    for record in result:
        state, title_name, year, payments, recipients = record
        entry = data_by_year_and_state[year][state]
        entry['state'] = state
        entry['totalPaymentInDollars'] += payments
        entry['totalRecipientCount'] += recipients

        # add to all years summary
        summary = all_years_summary[state]
        summary['state'] = state
        summary['totalPaymentInDollars'] += payments
        summary['totalRecipientCount'] += recipients

    # sort by total payment
    sorted_data_by_year = {}
    for year, states in data_by_year_and_state.items():
        sorted_entries = sorted(states.values(), key=lambda x: x['totalPaymentInDollars'], reverse=True)
        sorted_data_by_year[year] = sorted_entries

    # round the total payment
    for year, states in sorted_data_by_year.items():
        for state in states:
            state['totalPaymentInDollars'] = round(state['totalPaymentInDollars'], 2)

    # all years summary
    sorted_summary = sorted(all_years_summary.values(), key=lambda x: x['totalPaymentInDollars'], reverse=True)

    # round the total payment
    for state in sorted_summary:
        state['totalPaymentInDollars'] = round(state['totalPaymentInDollars'], 2)

    sorted_data_by_year[str(start_year) + '-' + str(end_year)] = sorted_summary

    result_dict = dict(sorted_data_by_year)

    return result_dict

def generate_title_i_total_county_distribution_response(title_id, start_year, end_year):
    session = Session()

    # construct the query
    program_query = session.query(
        PaymentByCounty.county_fips_code.label('countyFips'),
        Subtitle.name.label('subtitleName'),
        PaymentByCounty.year.label('year'),
        PaymentByCounty.payment.label('totalPaymentInDollars'),
        PaymentByCounty.recipient_count.label('totalRecipientCount')).join(
        Subtitle, PaymentByCounty.subtitle_id == Subtitle.id).filter(
        PaymentByCounty.title_id == title_id,
        PaymentByCounty.year.between(start_year, end_year)
    )

    # execute the query
    result = program_query.all()

    # create a nested dictionary to store data by year and county fips
    data_by_year_and_county = defaultdict(
        lambda: defaultdict(lambda: {'totalPaymentInDollars': 0, 'totalRecipientCount': 0}))
    all_years_summary = defaultdict(lambda: {'totalPaymentInDollars': 0, 'totalRecipientCount': 0})

    for record in result:
        county_fips, title_name, year, payments, recipients = record
        if payments is None:
            payments = 0
        if recipients is None:
            recipients = 0
        entry = data_by_year_and_county[year][county_fips]
        entry['countyFips'] = county_fips
        entry['totalPaymentInDollars'] += payments
        entry['totalRecipientCount'] += recipients

        # add to all years summary
        summary = all_years_summary[county_fips]
        summary['countyFips'] = county_fips
        summary['totalPaymentInDollars'] += payments
        summary['totalRecipientCount'] += recipients

    # sort by total payment
    sorted_data_by_year = {}
    for year, counties in data_by_year_and_county.items():
        sorted_entries = sorted(counties.values(), key=lambda x: x['totalPaymentInDollars'], reverse=True)
        sorted_data_by_year[year] = sorted_entries

    # round the total payment
    for year, counties in sorted_data_by_year.items():
        for county in counties:
            county['totalPaymentInDollars'] = round(county['totalPaymentInDollars'], 2)

    # all years summary
    sorted_summary = sorted(all_years_summary.values(), key=lambda x: x['totalPaymentInDollars'], reverse=True)

    # round the total payment
    for county in sorted_summary:
        county['totalPaymentInDollars'] = round(county['totalPaymentInDollars'], 2)

    sorted_data_by_year[str(start_year) + '-' + str(end_year)] = sorted_summary

    result_dict = dict(sorted_data_by_year)

    return result_dict

def generate_title_ii_total_state_distribution_response(title_id, start_year, end_year):
    session = Session()

    # construct the query
    program_query = (
        session.query(
            Payment.state_code.label('state'),
            Payment.year.label('year'),
            Payment.payment.label('totalPaymentInDollars')
        ).filter(
            Payment.title_id == title_id,
            Payment.year.between(start_year, end_year),
            # when calculating the title level summaries, only calculate Total CRP (sub_program_id == 102) from CRP (program_id == 108)
            or_(
                and_(
                    Payment.program_id == 108,
                    Payment.sub_program_id == 102
                ),
                Payment.program_id != 108
            )
        )
    )

    # execute the query
    result = program_query.all()

    # create a nested dictionary to store data by year and state
    data_by_year_and_state = defaultdict(
        lambda: defaultdict(lambda: {'totalPaymentInDollars': 0, 'totalRecipients': 0}))
    all_years_summary = defaultdict(lambda: {'totalPaymentInDollars': 0, 'totalRecipients': 0})

    for record in result:
        state, year, payments = record
        entry = data_by_year_and_state[year][state]
        entry['state'] = state
        entry['totalPaymentInDollars'] += payments

        # add to all years summary
        summary = all_years_summary[state]
        summary['state'] = state
        summary['totalPaymentInDollars'] += payments

    # sort by total payment
    sorted_data_by_year = {}
    for year, states in data_by_year_and_state.items():
        sorted_entries = sorted(states.values(), key=lambda x: x['totalPaymentInDollars'], reverse=True)
        sorted_data_by_year[year] = sorted_entries

    # round the total payment
    for year, states in sorted_data_by_year.items():
        for state in states:
            state['totalPaymentInDollars'] = round(state['totalPaymentInDollars'], 2)

    # all years summary
    sorted_summary = sorted(all_years_summary.values(), key=lambda x: x['totalPaymentInDollars'], reverse=True)

    # round the total payment
    for state in sorted_summary:
        state['totalPaymentInDollars'] = round(state['totalPaymentInDollars'], 2)

    sorted_data_by_year[str(start_year) + '-' + str(end_year)] = sorted_summary

    result_dict = dict(sorted_data_by_year)

    return result_dict

def generate_title_i_total_summary_response(title_id, start_year, end_year):
    session = Session()

    # construct the query
    program_query = session.query(
        Payment.state_code.label('state'),
        Title.name.label('titleName'),
        Payment.year.label('year'),
        Payment.payment.label('totalPaymentInDollars'),
        Payment.recipient_count.label('totalRecipientCount'),
        Subtitle.name.label('subtitleName')
    ).join(
        Title, Payment.title_id == Title.id
    ).join(
        Subtitle, Payment.subtitle_id == Subtitle.id
    ).filter(
        Payment.title_id == title_id,
        Payment.year.between(start_year, end_year)
    )

    # execute the query
    results = program_query.all()

    # Initialize dictionaries to store aggregated data
    title_summary = defaultdict(lambda: {
        'totalPaymentInDollars': 0,
        'totalRecipientCount': 0,
        'recipients': [],
        'subtitles': defaultdict(lambda: {
            'totalPaymentInDollars': 0,
            'totalRecipientCount': 0,
            'recipients': []
        })
    })

    # Process each record in the data
    for state, title_name, year, payment, recipients, subtitle in results:
        title_summary[title_name]['totalPaymentInDollars'] += payment
        title_summary[title_name]['totalRecipientCount'] += recipients
        title_summary[title_name]['recipients'].append(recipients)

        # Aggregate subtitle data
        subtitle_dict = title_summary[title_name]['subtitles'][subtitle]
        subtitle_dict['totalPaymentInDollars'] += payment
        subtitle_dict['totalRecipientCount'] += recipients
        subtitle_dict['recipients'].append(recipients)

    # Prepare the final summary
    final_summary = []
    for title, info in title_summary.items():
        average_recipient_count = sum(info['recipients']) / len(info['recipients']) if info['recipients'] else 0
        subtitle_list = []
        total_payment_title = info['totalPaymentInDollars']

        for subtitle_name, subtitle_info in info['subtitles'].items():
            subtitle_avg_recipients = sum(subtitle_info['recipients']) / len(subtitle_info['recipients']) if \
            subtitle_info['recipients'] else 0
            payment_percentage = (subtitle_info[
                                      'totalPaymentInDollars'] / total_payment_title * 100) if total_payment_title else 0
            subtitle_list.append({
                'programName': subtitle_name,
                'totalPaymentInDollars': round(subtitle_info['totalPaymentInDollars'], 2),
                'totalRecipientCount': subtitle_info['totalRecipientCount'],
                'averageRecipientCount': subtitle_avg_recipients,
                'totalPaymentInPercentage': round(payment_percentage, 2)
            })

        title_entry = {
            'titleName': title,
            'totalPaymentInDollars': round(info['totalPaymentInDollars'], 2),
            'totalRecipientCount': info['totalRecipientCount'],
            'averageRecipientCount': round(average_recipient_count, 2),
            'startYear': start_year,
            'endYear': end_year,
            'subtitles': subtitle_list
        }
        final_summary.append(title_entry)

    return final_summary


def generate_title_ii_total_summary_response(title_id, start_year, end_year):
    session = Session()

    # construct the query
    program_query = session.query(
        Title.name.label('titleName'),
        Program.name.label('programName'),
        func.sum(Payment.payment).label('programPaymentInDollars')
    ).join(
        Title, Payment.title_id == Title.id
    ).join(
        Program, and_(
            Payment.title_id == Program.title_id,
            Payment.program_id == Program.id
        )
    ).filter(
        Payment.title_id == title_id,
        Payment.year.between(start_year, end_year),
        # When calculating the title level summaries, only calculate Total CRP (sub_program_id == 102) from CRP (program_id == 108)
        or_(
            and_(
                Payment.program_id == 108,
                Payment.sub_program_id == 102
            ),
            Payment.program_id != 108
        )
    ).group_by(
        Payment.title_id,
        Payment.program_id,
        Title.name,
        Program.name
    )

    # execute the query
    results = program_query.all()

    # Process each record in the data
    program_list = []
    title_total_payment = sum(result.programPaymentInDollars for result in results)
    for title_name, program_name, program_payment in results:
        payment_percentage = (program_payment / title_total_payment * 100) if title_total_payment else 0
        program_list.append({
            'programName': program_name,
            'totalPaymentInDollars': program_payment,
            'totalPaymentInPercentage': round(payment_percentage, 2)
        })

    title_name = next(iter(set(result.titleName for result in results)), None) # get the first title name from the result
    title_entry = {
        'titleName': title_name,
        'totalPaymentInDollars': title_total_payment,
        'startYear': start_year,
        'endYear': end_year,
        'programs': program_list
    }

    return title_entry

def generate_title_i_state_distribution_response(subtitle_id, start_year, end_year):
    session = Session()

    # Construct the subquery
    subtitle_subquery = (session.query(func.sum(Payment.payment))
                         .filter(Payment.subtitle_id == subtitle_id, Payment.year.between(start_year, end_year)).scalar_subquery())
    subtitle_subquery_recipient_count = (session.query(func.sum(Payment.recipient_count))
                                         .filter(Payment.subtitle_id == subtitle_id, Payment.year.between(start_year, end_year)).scalar_subquery())

    # Construct the main query
    subtitle_query = session.query(
        Payment.state_code.label('state'),
        Subtitle.name.label('subtitleName'),
        (func.cast(func.sum(Payment.payment) / subtitle_subquery * 100, Numeric(5, 2))).label(
            'totalPaymentInPercentageNationwide'),
        func.sum(Payment.payment).label('totalPaymentInDollars'),
        func.round(func.avg(Payment.base_acres), 2).label('averageAreaInAcres'),
        func.cast(func.avg(Payment.recipient_count), BigInteger).label('averageRecipientCount'),
        func.cast(func.sum(Payment.recipient_count), Integer).label('totalRecipientCount'),
        (func.cast(func.sum(Payment.recipient_count) / subtitle_subquery_recipient_count * 100, Numeric(5, 2))).label(
            'averageRecipientCountInPercentageNationwide')
    ).join(
        Subtitle, Payment.subtitle_id == Subtitle.id
    ).filter(
        Payment.subtitle_id == subtitle_id,
        Payment.year.between(start_year, end_year)
    ).group_by(
        Payment.state_code, Subtitle.name
    ).order_by(
        desc('totalPaymentInPercentageNationwide')
    )
    # Extract the column names
    column_names = [item['name'] for item in subtitle_query.statement.column_descriptions]

    # Execute the query
    result = subtitle_query.all()

    # Build subtitle response dictionary
    subtitle_response_dict = dict()
    for row in result:
        response_dict = dict(zip(column_names, row))

        # Cleanup / renaming attributes
        response_dict["totalRecipientCountInPercentageNationwide"] = response_dict["averageRecipientCountInPercentageNationwide"]
        if response_dict['averageAreaInAcres'] is None:
            response_dict['averageAreaInAcres'] = 0.0
        subtitle_response_dict[response_dict['state']] = response_dict

    # Find all programs under the subtitle
    subtitle = Subtitle.query.filter_by(id=subtitle_id).first()
    programs = Program.query.filter_by(subtitle_id=subtitle.id).all()
    program_ids = [program.id for program in programs]

    # For each program, find the subprograms
    subprograms = []
    for program_id in program_ids:
        subprograms += SubProgram.query.filter_by(program_id=program_id).all()
    subprogram_ids = [subprogram.id for subprogram in subprograms]

    program_response_dict = dict()
    # For each program, find state code, total payment, total payment percentage, average recipient count,
    # and average base acres during the given years
    for program_id in program_ids:

        # Construct the subquery
        program_subquery_total_payment = (session.query(func.sum(Payment.payment))
                                          .filter(Payment.program_id == program_id, Payment.year.between(start_year, end_year))
                                          .label('totalPaymentInDollars'))
        program_subquery_recipient_count = (session.query(func.sum(Payment.recipient_count))
                                            .filter(Payment.program_id == program_id,
                                                    Payment.year.between(start_year, end_year)).scalar_subquery())

        total_years = end_year - start_year + 1  # Use total years to calculate average recipient count

        # Construct the main query
        program_query = session.query(
            Payment.state_code.label('state'),
            Program.name.label('programName'),
            func.sum(Payment.payment).label('totalPaymentInDollars'),
            func.cast(func.sum(Payment.recipient_count), Integer).label('totalRecipientCount'),
            func.round(func.avg(Payment.base_acres), 2).label('averageAreaInAcres'),
            func.cast(func.sum(Payment.recipient_count) / total_years, BigInteger).label('averageRecipientCount'),
            (func.cast(func.sum(Payment.payment) / program_subquery_total_payment * 100, Numeric(5, 2))).label(
                'totalPaymentInPercentageNationwide'),
            (func.cast(func.sum(Payment.recipient_count) / program_subquery_recipient_count * 100,
                       Numeric(5, 2))).label(
                'averageRecipientCountInPercentageNationwide')
        ).join(
            Program, Payment.program_id == Program.id
        ).filter(
            Payment.program_id == program_id,
            Payment.year.between(start_year, end_year)
        ).group_by(
            Program.name, Payment.state_code
        ).order_by(
            Payment.state_code, desc('totalPaymentInPercentageNationwide')
        )

        # Extract the column names
        column_names = [item['name'] for item in program_query.statement.column_descriptions]

        # Execute the query
        result = program_query.all()

        for row in result:
            response_dict = dict(zip(column_names, row))
            state = response_dict['state']

            # Cleanup / renaming attributes
            response_dict["totalRecipientCountInPercentageNationwide"] = response_dict[
                "averageRecipientCountInPercentageNationwide"]
            response_dict['subPrograms'] = []
            if response_dict['averageAreaInAcres'] is None:
                response_dict['averageAreaInAcres'] = 0.0
            del response_dict['state']

            if state not in program_response_dict:
                program_response_dict[state] = {"programs": [response_dict]}
            else:
                program_response_dict[state]["programs"].append(response_dict)

    subprogram_response_dict = dict()
    for subprogram_id in subprogram_ids:
        # Construct the subquery
        subprogram_subquery = (session.query(func.sum(Payment.payment))
                               .filter(Payment.sub_program_id == subprogram_id, Payment.year.between(start_year, end_year))
                               .label('totalPaymentInDollars'))

        # Construct the main query
        subprogram_query = (session.query(
            Payment.state_code.label('state'),
            Program.name.label('programName'),
            SubProgram.name.label('subProgramName'),
            func.sum(Payment.payment).label('totalPaymentInDollars'),
            (func.cast(func.sum(Payment.payment) / subprogram_subquery * 100, Numeric(5, 2))).label(
                'totalPaymentInPercentageNationwide'),
            func.round(func.avg(Payment.base_acres), 2).label('averageAreaInAcres'),
            func.cast(func.avg(Payment.recipient_count), BigInteger).label('averageRecipientCount')
        ).join(
            SubProgram, Payment.sub_program_id == SubProgram.id
        ).join(
            Program, Payment.program_id == Program.id
        ).filter(
            Payment.sub_program_id == subprogram_id,
            Payment.year.between(start_year, end_year)
        ).group_by(
            Program.name, SubProgram.name, Payment.state_code
        ).order_by(
            Payment.state_code, desc('totalPaymentInPercentageNationwide')
        ))

        # Execute the query
        result = subprogram_query.all()

        # Extract the column names
        column_names = [item['name'] for item in subprogram_query.statement.column_descriptions]

        for row in result:
            response_dict = dict(zip(column_names, row))
            state = response_dict['state']
            program_name = response_dict['programName']

            # Cleanup / renaming attributes
            if response_dict['averageAreaInAcres'] is None:
                response_dict['averageAreaInAcres'] = 0.0
            del response_dict['state']
            del response_dict['programName']

            if state not in subprogram_response_dict:
                subprogram_response_dict[state] = dict()
                subprogram_response_dict[state][program_name] = [response_dict]
            else:
                if program_name in subprogram_response_dict[state]:
                    subprogram_response_dict[state][program_name].append(response_dict)
                else:
                    subprogram_response_dict[state][program_name] = [response_dict]

    # Merge the subtitle and program response dictionaries
    for state in subtitle_response_dict:
        if state in program_response_dict:
            subtitle_response_dict[state].update(program_response_dict[state])
            for program in subtitle_response_dict[state]["programs"]:
                if state in subprogram_response_dict and program["programName"] in subprogram_response_dict[state]:
                    program["subPrograms"] = subprogram_response_dict[state][program["programName"]]

                if subtitle_response_dict[state]["totalPaymentInDollars"] != 0.0:
                    program["totalPaymentInPercentageWithinState"] = (
                        round(program["totalPaymentInDollars"] / subtitle_response_dict[state]["totalPaymentInDollars"] * 100, 2))
                else:
                    program["totalPaymentInPercentageWithinState"] = 0.0

                if subtitle_response_dict[state]["totalRecipientCount"] != 0:
                    program["totalRecipientCountInPercentageWithinState"] = (
                        round(program["totalRecipientCount"] / subtitle_response_dict[state]["totalRecipientCount"] * 100, 2))
                    # TODO: Temporary fix. The below attribute may need to be calculated based on the average recipient count or removed if not needed.
                    program["averageRecipientCountInPercentageWithinState"] = program["totalRecipientCountInPercentageWithinState"]
                else:
                    program["averageRecipientCountInPercentageWithinState"] = 0.0
                    program["totalRecipientCountInPercentageWithinState"] = 0.0

                for subprogram in program["subPrograms"]:
                    if subtitle_response_dict[state]["totalPaymentInDollars"] != 0.0:
                        subprogram["totalPaymentInPercentageWithinState"] = (
                            round(subprogram["totalPaymentInDollars"] /
                                  subtitle_response_dict[state]["totalPaymentInDollars"] * 100, 2))
                    else:
                        subprogram["totalPaymentInPercentageWithinState"] = 0.0
        else:
            subtitle_response_dict[state].update({"programs": []})

    # Create endpoint response dictionary
    endpoint_response_list = []
    for state in subtitle_response_dict:
        endpoint_response_list.append(subtitle_response_dict[state])
    response = {str(start_year) + "-" + str(end_year): endpoint_response_list}

    return response


def generate_title_i_summary_response(subtitle_id, start_year, end_year):
    session = Session()

    subtitle_recipient_avg_count_subquery = (session.query(func.sum(Payment.recipient_count).label("recipientCount"), Payment.year)
                                             .filter(Payment.subtitle_id == subtitle_id, Payment.year.between(start_year, end_year))
                                             .group_by(Payment.year))
    subtitle_avg_recipient_count = session.query(func.avg(subtitle_recipient_avg_count_subquery.subquery().c.recipientCount))

    # Construct the main query
    subtitle_query = (session.query(
        Subtitle.name.label('subtitleName'),
        func.sum(Payment.payment).label('totalPaymentInDollars'),
        func.cast(func.sum(Payment.recipient_count), Integer).label('totalRecipientCount'),
        func.cast(subtitle_avg_recipient_count, BigInteger).label('averageRecipientCount')
    ).join(
        Subtitle, Payment.subtitle_id == Subtitle.id
    ).filter(
        Payment.subtitle_id == subtitle_id, Payment.year.between(start_year, end_year)
    ).group_by(
        Subtitle.name
    ))

    # Extract the column names
    column_names = [item['name'] for item in subtitle_query.statement.column_descriptions]

    # Execute the query
    subtitle_result = subtitle_query.all()

    # Build subtitle response dictionary
    subtitle_response_dict = dict()
    for row in subtitle_result:
        subtitle_response_dict = dict(zip(column_names, row))
        subtitle_response_dict["startYear"] = start_year
        subtitle_response_dict["endYear"] = end_year
        subtitle_response_dict["programs"] = []

    # Find all programs under the subtitle
    subtitle = Subtitle.query.filter_by(id=subtitle_id).first()
    programs = Program.query.filter_by(subtitle_id=subtitle.id).all()
    program_ids = [program.id for program in programs]

    # Construct the subquery
    subtitle_subquery = (session.query(func.sum(Payment.payment))
                         .filter(Payment.subtitle_id == subtitle_id, Payment.year.between(start_year, end_year)).scalar_subquery())

    # For each program, total payment and total payment percentage during the given years
    for program_id in program_ids:

        # Construct the subquery
        program_subquery = (session.query(func.sum(Payment.payment))
                            .filter(Payment.program_id == program_id,
                                    Payment.year.between(start_year, end_year))
                            .label('totalPaymentInDollars'))

        program_recipient_avg_count_subquery = (
            session.query(func.sum(Payment.recipient_count).label("recipientCount"), Payment.year)
            .filter(Payment.program_id == program_id, Payment.year.between(start_year, end_year))
            .group_by(Payment.year))
        program_avg_recipient_count = session.query(
            func.avg(program_recipient_avg_count_subquery.subquery().c.recipientCount))

        # Construct the main query
        program_query = (session.query(
            Program.name.label('programName'),
            func.sum(Payment.payment).label('totalPaymentInDollars'),
            func.cast(func.sum(Payment.recipient_count), Integer).label('totalRecipientCount'),
            func.cast(program_avg_recipient_count, BigInteger).label('averageRecipientCount'),
            (func.cast(func.sum(Payment.payment) / subtitle_subquery * 100, Numeric(5, 2))).label(
                'totalPaymentInPercentage')
        ).join(
            Program, Payment.program_id == Program.id
        ).filter(
            Payment.program_id == program_id,
            Payment.year.between(start_year, end_year)
        ).group_by(
            Program.name
        ))

        # Extract the column names
        column_names = [item['name'] for item in program_query.statement.column_descriptions]

        # Execute the query
        program_result = program_query.all()

        for row in program_result:
            response_dict = dict(zip(column_names, row))

            # Cleanup / renaming attributes
            response_dict['subPrograms'] = []
            subtitle_response_dict["programs"].append(response_dict)

        # For each program, find the subprograms
        subprograms = SubProgram.query.filter_by(program_id=program_id).all()
        subprogram_ids = [subprogram.id for subprogram in subprograms]

        for subprogram_id in subprogram_ids:
            # Construct the main query
            subprogram_query = (session.query(
                Program.name.label('programName'),
                SubProgram.name.label('subProgramName'),
                func.sum(Payment.payment).label('totalPaymentInDollars'),
                (func.cast(func.sum(Payment.payment) / program_subquery * 100, Numeric(5, 2))).label(
                    'totalPaymentInPercentage')
            ).join(
                SubProgram, Payment.sub_program_id == SubProgram.id
            ).join(
                Program, Payment.program_id == Program.id
            ).filter(
                Payment.sub_program_id == subprogram_id,
                Payment.year.between(start_year, end_year)
            ).group_by(
                Program.name, SubProgram.name
            ))

            # Execute the query
            subprogram_result = subprogram_query.all()

            # Extract the column names
            column_names = [item['name'] for item in subprogram_query.statement.column_descriptions]

            for row in subprogram_result:
                response_dict = dict(zip(column_names, row))
                program_name = response_dict['programName']
                del response_dict['programName']

                for program in subtitle_response_dict["programs"]:
                    if program["programName"] == program_name:
                        program["subPrograms"].append(response_dict)

    return subtitle_response_dict


def _title_i_subprogram_metrics_all_zero(subprogram):
    """True when every payment/recipient metric is zero or absent (omit from JSON)."""
    for key in (
        "totalPaymentInDollars",
        "totalPaymentInPercentageNationwide",
        "averageAreaInAcres",
        "averageRecipientCount",
        "totalPaymentInPercentageWithinState",
    ):
        v = subprogram.get(key)
        if v is None:
            continue
        try:
            if float(v) != 0.0:
                return False
        except (TypeError, ValueError):
            return False
    return True


def generate_title_i_subtitle_county_distribution_response(subtitle_id, start_year, end_year):
    session = Session()

    # Construct the subquery
    subtitle_subquery = (session.query(func.sum(PaymentByCounty.payment))
                         .filter(PaymentByCounty.subtitle_id == subtitle_id,
                                 PaymentByCounty.year.between(start_year, end_year)).scalar_subquery())
    subtitle_subquery_recipient_count = (session.query(func.sum(PaymentByCounty.recipient_count))
                                         .filter(PaymentByCounty.subtitle_id == subtitle_id,
                                                 PaymentByCounty.year.between(start_year, end_year)).scalar_subquery())

    # Construct the main query
    subtitle_query = session.query(
        PaymentByCounty.county_fips_code.label('countyFips'),
        County.name.label('countyName'),
        County.state_code.label("state"),
        Subtitle.name.label('subtitleName'),
        (func.cast(func.sum(PaymentByCounty.payment) / subtitle_subquery * 100, Numeric(5, 2))).label(
            'totalPaymentInPercentageNationwide'),
        func.sum(PaymentByCounty.payment).label('totalPaymentInDollars'),
        func.round(func.avg(PaymentByCounty.base_acres), 2).label('averageAreaInAcres'),
        func.cast(func.avg(PaymentByCounty.recipient_count), BigInteger).label('averageRecipientCount'),
        func.cast(func.sum(PaymentByCounty.recipient_count), Integer).label('totalRecipientCount'),
        (func.cast(func.sum(PaymentByCounty.recipient_count) / subtitle_subquery_recipient_count * 100, Numeric(5,
                                                                                                           2))).label(
            'averageRecipientCountInPercentageNationwide')
    ).join(
        Subtitle, PaymentByCounty.subtitle_id == Subtitle.id
    ).outerjoin(County, PaymentByCounty.county_fips_code == County.fips_code).filter(
        PaymentByCounty.subtitle_id == subtitle_id,
        PaymentByCounty.year.between(start_year, end_year)
    ).group_by(
        PaymentByCounty.county_fips_code, County.name, County.state_code, Subtitle.name,
    ).order_by(
        desc('totalPaymentInPercentageNationwide')
    )

    # Extract the column names
    column_names = [item['name'] for item in subtitle_query.statement.column_descriptions]

    # Execute the query
    result = subtitle_query.all()

    # Build subtitle response dictionary
    subtitle_response_dict = dict()
    for row in result:
        response_dict = dict(zip(column_names, row))

        # Cleanup / renaming attributes
        response_dict["totalRecipientCountInPercentageNationwide"] = response_dict[
            "averageRecipientCountInPercentageNationwide"]
        if response_dict['averageAreaInAcres'] is None:
            response_dict['averageAreaInAcres'] = 0.0
        subtitle_response_dict[response_dict['countyFips']] = response_dict

    # Find all programs under the subtitle
    subtitle = Subtitle.query.filter_by(id=subtitle_id).first()
    programs = Program.query.filter_by(subtitle_id=subtitle.id).all()
    program_ids = [program.id for program in programs]

    # For each program, find the subprograms
    subprograms = []
    for program_id in program_ids:
        subprograms += SubProgram.query.filter_by(program_id=program_id).all()
    subprogram_ids = [subprogram.id for subprogram in subprograms]

    program_response_dict = dict()
    # For each program, find state code, total payment, total payment percentage, average recipient count,
    # and average base acres during the given years
    for program_id in program_ids:

        # Construct the subquery
        program_subquery_total_payment = (session.query(func.sum(PaymentByCounty.payment))
                                          .filter(PaymentByCounty.program_id == program_id,
                                                  PaymentByCounty.year.between(start_year, end_year))
                                          .label('totalPaymentInDollars'))
        program_subquery_recipient_count = (session.query(func.sum(PaymentByCounty.recipient_count))
                                            .filter(PaymentByCounty.program_id == program_id,
                                                    PaymentByCounty.year.between(start_year, end_year)).scalar_subquery())

        total_years = end_year - start_year + 1  # Use total years to calculate average recipient count

        # Construct the main query
        program_query = session.query(
            PaymentByCounty.county_fips_code.label('countyFips'),
            Program.name.label('programName'),
            func.sum(PaymentByCounty.payment).label('totalPaymentInDollars'),
            func.cast(func.sum(PaymentByCounty.recipient_count), Integer).label('totalRecipientCount'),
            func.round(func.avg(PaymentByCounty.base_acres), 2).label('averageAreaInAcres'),
            func.cast(func.sum(PaymentByCounty.recipient_count) / total_years, BigInteger).label(
                'averageRecipientCount'),
            (func.cast(func.sum(PaymentByCounty.payment) / program_subquery_total_payment * 100, Numeric(5, 2))).label(
                'totalPaymentInPercentageNationwide'),
            (func.cast(func.sum(PaymentByCounty.recipient_count) / program_subquery_recipient_count * 100,
                       Numeric(5, 2))).label(
                'averageRecipientCountInPercentageNationwide')
        ).join(
            Program, PaymentByCounty.program_id == Program.id
        ).filter(
            PaymentByCounty.program_id == program_id,
            PaymentByCounty.year.between(start_year, end_year)
        ).group_by(
            Program.name, PaymentByCounty.county_fips_code
        ).order_by(
            PaymentByCounty.county_fips_code, desc('totalPaymentInPercentageNationwide')
        )

        # Extract the column names
        column_names = [item['name'] for item in program_query.statement.column_descriptions]

        # Execute the query
        result = program_query.all()

        for row in result:
            response_dict = dict(zip(column_names, row))
            county_fips = response_dict['countyFips']

            # Cleanup / renaming attributes
            response_dict["totalRecipientCountInPercentageNationwide"] = response_dict[
                "averageRecipientCountInPercentageNationwide"]
            response_dict['subPrograms'] = []
            if response_dict['averageAreaInAcres'] is None:
                response_dict['averageAreaInAcres'] = 0.0
            del response_dict['countyFips']

            if county_fips not in program_response_dict:
                program_response_dict[county_fips] = {"programs": [response_dict]}
            else:
                program_response_dict[county_fips]["programs"].append(response_dict)

    subprogram_response_dict = dict()
    for subprogram_id in subprogram_ids:
        # Construct the subquery
        subprogram_subquery = (session.query(func.sum(PaymentByCounty.payment))
                               .filter(PaymentByCounty.sub_program_id == subprogram_id,
                                       PaymentByCounty.year.between(start_year, end_year))
                               .label('totalPaymentInDollars'))

        # Construct the main query
        subprogram_query = (session.query(
            PaymentByCounty.county_fips_code.label('countyFips'),
            Program.name.label('programName'),
            SubProgram.name.label('subProgramName'),
            func.sum(PaymentByCounty.payment).label('totalPaymentInDollars'),
            (func.cast(func.sum(PaymentByCounty.payment) / subprogram_subquery * 100, Numeric(5, 2))).label(
                'totalPaymentInPercentageNationwide'),
            func.round(func.avg(PaymentByCounty.base_acres), 2).label('averageAreaInAcres'),
            func.cast(func.avg(PaymentByCounty.recipient_count), BigInteger).label('averageRecipientCount')
        ).join(
            SubProgram, PaymentByCounty.sub_program_id == SubProgram.id
        ).join(
            Program, PaymentByCounty.program_id == Program.id
        ).filter(
            PaymentByCounty.sub_program_id == subprogram_id,
            PaymentByCounty.year.between(start_year, end_year)
        ).group_by(
            Program.name, SubProgram.name, PaymentByCounty.county_fips_code
        ).order_by(
            PaymentByCounty.county_fips_code, desc('totalPaymentInPercentageNationwide')
        ))

        # Execute the query
        result = subprogram_query.all()

        # Extract the column names
        column_names = [item['name'] for item in subprogram_query.statement.column_descriptions]

        for row in result:
            response_dict = dict(zip(column_names, row))
            county_fips = response_dict['countyFips']
            program_name = response_dict['programName']

            # Cleanup / renaming attributes
            if response_dict['averageAreaInAcres'] is None:
                response_dict['averageAreaInAcres'] = 0.0
            del response_dict['countyFips']
            del response_dict['programName']

            if county_fips not in subprogram_response_dict:
                subprogram_response_dict[county_fips] = dict()
                subprogram_response_dict[county_fips][program_name] = [response_dict]
            else:
                if program_name in subprogram_response_dict[county_fips]:
                    subprogram_response_dict[county_fips][program_name].append(response_dict)
                else:
                    subprogram_response_dict[county_fips][program_name] = [response_dict]

    # Merge the subtitle and program response dictionaries
    for county_fips in subtitle_response_dict:
        if county_fips in program_response_dict:
            subtitle_response_dict[county_fips].update(program_response_dict[county_fips])
            for program in subtitle_response_dict[county_fips]["programs"]:
                _sub_pay = subtitle_response_dict[county_fips]["totalPaymentInDollars"]
                if _sub_pay is None:
                    _sub_pay = 0.0
                _sub_recipient_total = subtitle_response_dict[county_fips]["totalRecipientCount"]
                if _sub_recipient_total is None:
                    _sub_recipient_total = 0

                if county_fips in subprogram_response_dict and program["programName"] in subprogram_response_dict[
                    county_fips]:
                    program["subPrograms"] = subprogram_response_dict[county_fips][program["programName"]]

                _prog_pay = program["totalPaymentInDollars"]
                if _prog_pay is None:
                    _prog_pay = 0.0
                if _sub_pay != 0.0:
                    program["totalPaymentInPercentageWithinState"] = round(_prog_pay / _sub_pay * 100, 2)
                else:
                    program["totalPaymentInPercentageWithinState"] = 0.0

                _prog_recipient_total = program["totalRecipientCount"]
                if _prog_recipient_total is None:
                    _prog_recipient_total = 0
                if _sub_recipient_total != 0:
                    program["totalRecipientCountInPercentageWithinState"] = round(
                        _prog_recipient_total / _sub_recipient_total * 100, 2)
                    # TODO: Temporary fix. The below attribute may need to be calculated based on the average recipient count or removed if not needed.
                    program["averageRecipientCountInPercentageWithinState"] = program[
                        "totalRecipientCountInPercentageWithinState"]
                else:
                    program["averageRecipientCountInPercentageWithinState"] = 0.0
                    program["totalRecipientCountInPercentageWithinState"] = 0.0

                for subprogram in program["subPrograms"]:
                    _subp_pay = subprogram["totalPaymentInDollars"]
                    if _subp_pay is None:
                        _subp_pay = 0.0
                    if _sub_pay != 0.0:
                        subprogram["totalPaymentInPercentageWithinState"] = round(
                            _subp_pay / _sub_pay * 100, 2)
                    else:
                        subprogram["totalPaymentInPercentageWithinState"] = 0.0
                program["subPrograms"] = [
                    sp for sp in program["subPrograms"] if not _title_i_subprogram_metrics_all_zero(sp)
                ]
        else:
            subtitle_response_dict[county_fips].update({"programs": []})

    # Create endpoint response dictionary
    endpoint_response_list = []
    for county_fips in subtitle_response_dict:
        endpoint_response_list.append(subtitle_response_dict[county_fips])
    response = {str(start_year) + "-" + str(end_year): endpoint_response_list}

    return response

def generate_title_ii_state_distribution_response(program_id, start_year, end_year, practice_code=None):
    session = Session()

    # Get program name
    program_name = session.query(Program.name).filter(Program.id == program_id).first()[0]

    total_crp_sub_program_id = None
    if program_name == TITLE_II_CRP_PROGRAM_NAME:
        # Find ID of the sub program with name 'Total CRP' for the program
        total_crp_sub_program_id = session.query(SubProgram.id).filter(SubProgram.program_id == program_id,
                                                                       SubProgram.name == 'Total CRP').first()[0]

    # Get sub programs for the program
    sub_programs_query = session.query(SubProgram.id.label('subProgramId'),
                                       SubProgram.name.label("subProgramName")
                                       ).filter(SubProgram.program_id == program_id)

    # Extract the column names
    sub_programs_column_names = [item['name'] for item in sub_programs_query.statement.column_descriptions]

    # Execute the query
    sub_programs_result = sub_programs_query.all()

    sub_programs_dict = dict()
    for row in sub_programs_result:
        response_dict = dict(zip(sub_programs_column_names, row))
        sub_program_name = response_dict['subProgramName']
        del response_dict['subProgramName']

        sub_programs_dict[sub_program_name] = response_dict

    # Get sub-sub programs for the sub program
    for sub_program_name in sub_programs_dict:

        sub_sub_programs_query = session.query(SubSubProgram.id.label('subSubProgramId'),
                                               SubSubProgram.name.label("subSubProgramName")
                                               ).filter(SubSubProgram.sub_program_id == sub_programs_dict[sub_program_name]['subProgramId'])

        # Extract the column names
        sub_sub_programs_column_names = [item['name'] for item in sub_sub_programs_query.statement.column_descriptions]

        # Execute the query
        sub_sub_programs_result = sub_sub_programs_query.all()

        sub_sub_programs_list = []
        for row in sub_sub_programs_result:
            response_dict = dict(zip(sub_sub_programs_column_names, row))
            sub_sub_programs_list.append(response_dict)

        sub_programs_dict[sub_program_name]["subSubPrograms"] = sub_sub_programs_list

    # Get practice categories for the program
    practice_categories_query = session.query(
        PracticeCategory.display_name.label('practiceCategoryName'),
        PracticeCategory.category_grouping.label('statuteName')
    ).filter(
        PracticeCategory.program_id == program_id
    )

    # Extract the column names
    practice_categories_column_names = [item['name'] for item in practice_categories_query.statement.column_descriptions]

    # Execute the query
    practice_categories_result = practice_categories_query.all()

    practice_categories_dict = dict()
    for row in practice_categories_result:
        response_dict = dict(zip(practice_categories_column_names, row))
        statute_name = response_dict['statuteName']

        # Cleanup / renaming attributes
        del response_dict['statuteName']

        response_dict["totalPaymentInDollars"] = 0.0
        response_dict["totalPaymentInPercentageNationwide"] = 0.0
        response_dict["totalPaymentInPercentageWithinState"] = 0.0

        if statute_name not in practice_categories_dict:
            practice_categories_dict[statute_name] = {'practiceCategories': [response_dict]}
        else:
            practice_categories_dict[statute_name]['practiceCategories'].append(response_dict)

    # Extract practice category groupings from the practice categories dict
    practice_category_groupings = list()
    for statute_name in practice_categories_dict:
        practice_category_groupings.append(statute_name)

    # Get total payment for each state based on practice category groupings
    state_total_payment_by_practice_category_grouping_query = (session.query(
        Payment.state_code.label('state'),
        PracticeCategory.category_grouping.label('statuteName'),
        func.sum(Payment.payment).label('totalPaymentInDollars')
    ).join(
        PracticeCategory, Payment.practice_category_id == PracticeCategory.id
    ).filter(
        Payment.program_id == program_id,
        Payment.year.between(start_year, end_year),
        PracticeCategory.program_id == program_id
    ).group_by(
        Payment.state_code, PracticeCategory.category_grouping,
    ).order_by(
        Payment.state_code, PracticeCategory.category_grouping
    ))

    # Extract the column names
    state_total_payment_by_practice_category_grouping_column_names = [item['name'] for item in state_total_payment_by_practice_category_grouping_query.statement.column_descriptions]

    # Execute the query
    state_total_payment_by_practice_category_grouping_result = state_total_payment_by_practice_category_grouping_query.all()

    # Create result dictionary
    state_practice_category_grouping_dict = dict()
    total_payment_by_practice_category_grouping_dict = dict()
    for row in state_total_payment_by_practice_category_grouping_result:
        response_dict = dict(zip(state_total_payment_by_practice_category_grouping_column_names, row))
        state = response_dict['state']

        # Cleanup / renaming attributes
        del response_dict['state']

        if state in state_practice_category_grouping_dict:
            state_practice_category_grouping_dict[state]["statutes"].append(response_dict)
        else:
            state_practice_category_grouping_dict[state] = {"statutes": [response_dict]}

        # Calculate total payment by practice category groupings
        if response_dict['statuteName'] in total_payment_by_practice_category_grouping_dict:
            total_payment_by_practice_category_grouping_dict[response_dict['statuteName']] += response_dict['totalPaymentInDollars']
        else:
            total_payment_by_practice_category_grouping_dict[response_dict['statuteName']] = response_dict['totalPaymentInDollars']

    # Add missing statutes with zero payment
    for state in state_practice_category_grouping_dict:
        practice_category_groupings_copy = practice_category_groupings.copy()

        for statute in state_practice_category_grouping_dict[state]["statutes"]:
            if statute["statuteName"] in practice_category_groupings_copy:
                practice_category_groupings_copy.remove(statute["statuteName"])

        for statute_name in practice_category_groupings_copy:
            state_practice_category_grouping_dict[state]["statutes"].append({
                "statuteName": statute_name,
                "totalPaymentInDollars": 0.0
            })

    # Get total payment by practice categories
    state_total_payment_by_practice_category_query = (session.query(
        Payment.state_code.label('state'),
        PracticeCategory.display_name.label('practiceCategoryName'),
        PracticeCategory.category_grouping.label('statuteName'),
        func.sum(Payment.payment).label('totalPaymentInDollars')
    ).join(
        PracticeCategory, Payment.practice_category_id == PracticeCategory.id
    ).filter(
        Payment.program_id == program_id,
        Payment.year.between(start_year, end_year),
        PracticeCategory.program_id == program_id
    ).group_by(
        Payment.state_code, PracticeCategory.category_grouping, PracticeCategory.display_name
    ).order_by(
        Payment.state_code, PracticeCategory.category_grouping, PracticeCategory.display_name
    ))

    # Extract the column names
    state_total_payment_by_practice_categories_column_names = [item['name'] for item in state_total_payment_by_practice_category_query.statement.column_descriptions]

    # Execute the query
    state_total_payment_by_practice_categories_result = state_total_payment_by_practice_category_query.all()

    # Generate result dictionary
    state_total_payment_by_practice_categories_dict = dict()
    for row in state_total_payment_by_practice_categories_result:
        response_dict = dict(zip(state_total_payment_by_practice_categories_column_names, row))
        state = response_dict['state']
        statute_name = response_dict['statuteName']

        # Cleanup / renaming attributes
        del response_dict['state']
        del response_dict['statuteName']
        response_dict["totalPaymentInPercentageNationwide"] = 0.0
        response_dict["totalPaymentInPercentageWithinState"] = 0.0

        if state in state_total_payment_by_practice_categories_dict:
            if statute_name in state_total_payment_by_practice_categories_dict[state]:
                state_total_payment_by_practice_categories_dict[state][statute_name]['practiceCategories'].append(response_dict)
            else:
                state_total_payment_by_practice_categories_dict[state][statute_name] = {'practiceCategories': [response_dict]}
        else:
            state_total_payment_by_practice_categories_dict[state] = {statute_name: {'practiceCategories': [response_dict]}}

    # add missing practice categories with zero payment
    for state in state_total_payment_by_practice_categories_dict:

        for statute in state_total_payment_by_practice_categories_dict[state]:
            statute_dict = state_total_payment_by_practice_categories_dict[state][statute]
            for practice_category in practice_categories_dict[statute]['practiceCategories']:
                found = False
                for practice in statute_dict['practiceCategories']:
                    if practice['practiceCategoryName'] == practice_category['practiceCategoryName']:
                        found = True
                        break
                if not found:
                    statute_dict['practiceCategories'].append({
                        'practiceCategoryName': practice_category['practiceCategoryName'],
                        'totalPaymentInDollars': 0.0,
                        'totalPaymentInPercentageNationwide': 0.0,
                        'totalPaymentInPercentageWithinState': 0.0
                    })

        for statute_name in practice_categories_dict:
            if statute_name not in state_total_payment_by_practice_categories_dict[state]:
                state_total_payment_by_practice_categories_dict[state].update({statute_name: practice_categories_dict[statute_name]})

    for state in state_total_payment_by_practice_categories_dict:
        for statute in state_total_payment_by_practice_categories_dict[state]:
            state_total_payment_by_practice_categories_dict[state][statute]['practiceCategories'] = sorted(state_total_payment_by_practice_categories_dict[state][statute]['practiceCategories'], key=lambda x: x['totalPaymentInDollars'], reverse=True)

    # Get practice codes list, if provided in the request
    practice_codes_list = practice_code.split("|") if practice_code else []

    # Get total payment by practice codes
    state_total_payment_by_practice_code_query = (session.query(
        Payment.state_code.label('state'),
        PracticeCategory.display_name.label('practiceCategoryName'),
        Payment.practice_code.label('practiceCode'),
        Practice.name.label('practiceName'),
        func.sum(Payment.payment).label('totalPaymentInDollars')
    ).join(
        PracticeCategory, Payment.practice_category_id == PracticeCategory.id
    ).join(
        Practice, Payment.practice_code == Practice.code
    ).filter(
        Payment.program_id == program_id,
        Payment.year.between(start_year, end_year),
        PracticeCategory.program_id == program_id,
        Payment.practice_code.in_(practice_codes_list) if practice_codes_list else True
    ).group_by(
        Payment.state_code, PracticeCategory.display_name,
        Payment.practice_code, Practice.name
    ).order_by(
        Payment.state_code, PracticeCategory.display_name, Payment.practice_code
    ))

    # Extract the column names
    state_total_payment_by_practice_code_column_names = [item['name'] for item in state_total_payment_by_practice_code_query.statement.column_descriptions]

    # Execute the query
    state_total_payment_by_practice_code_result = state_total_payment_by_practice_code_query.all()

    # Generate result dictionary
    state_total_payment_by_practice_code_dict = dict()

    for row in state_total_payment_by_practice_code_result:
        response_dict = dict(zip(state_total_payment_by_practice_code_column_names, row))

        state = response_dict['state']
        practice_category_name = response_dict['practiceCategoryName']
        response_dict['practiceName'] = str(response_dict['practiceName']) + ' (' + response_dict['practiceCode'] + ')'

        # Cleanup / renaming attributes
        del response_dict['state']
        del response_dict['practiceCode']
        del response_dict['practiceCategoryName']

        if state in state_total_payment_by_practice_code_dict:
            if practice_category_name in state_total_payment_by_practice_code_dict[state]:
                state_total_payment_by_practice_code_dict[state][practice_category_name]['practices'].append(response_dict)
            else:
                state_total_payment_by_practice_code_dict[state][practice_category_name] = {'practices': [response_dict]}
        else:
            state_total_payment_by_practice_code_dict[state] = {practice_category_name: {'practices': [response_dict]}}

    for state in state_total_payment_by_practice_categories_dict:
        for statute in state_total_payment_by_practice_categories_dict[state]:
            for practice_category in state_total_payment_by_practice_categories_dict[state][statute]['practiceCategories']:
                if state in state_total_payment_by_practice_code_dict and practice_category['practiceCategoryName'] in state_total_payment_by_practice_code_dict[state]:
                    practice_category['practices'] = state_total_payment_by_practice_code_dict[state][practice_category['practiceCategoryName']]['practices']
                else:
                    practice_category['practices'] = []

    # Get sum of payment for the given period grouped by practice category
    total_payment_by_practice_categories_query = (session.query(
        PracticeCategory.display_name.label('practiceCategoryName'),
        func.sum(Payment.payment).label('totalPaymentInDollars')
    ).join(
        PracticeCategory, Payment.practice_category_id == PracticeCategory.id
    ).filter(
        Payment.program_id == program_id,
        Payment.year.between(start_year, end_year),
        PracticeCategory.program_id == program_id
    ).group_by(
        PracticeCategory.display_name
    ).order_by(
        desc('totalPaymentInDollars')
    ))

    # Extract the column names
    total_payment_by_practice_categories_column_names = [item['name'] for item in
                                                         total_payment_by_practice_categories_query.statement.column_descriptions]

    # Execute the query
    total_payment_by_practice_categories_result = total_payment_by_practice_categories_query.all()

    # Generate result dictionary
    total_payment_by_practice_categories_dict = dict()
    for row in total_payment_by_practice_categories_result:
        response_dict = dict(zip(total_payment_by_practice_categories_column_names, row))
        practice_category_name = response_dict['practiceCategoryName']

        # Cleanup / renaming attributes
        del response_dict['practiceCategoryName']

        total_payment_by_practice_categories_dict[practice_category_name] = response_dict

    # Get total values for by sub programs by state
    state_total_values_by_sub_programs_query = (session.query(
        Payment.state_code.label('state'),
        SubProgram.name.label('subProgramName'),
        func.sum(Payment.payment).label('totalPaymentInDollars'),
        func.cast(func.sum(Payment.recipient_count).label('totalRecipients'), Integer),
        func.cast(func.sum(Payment.farm_count).label('totalFarms'), Integer),
        func.cast(func.sum(Payment.contract_count).label('totalContracts'), Integer),
        func.cast(func.sum(Payment.base_acres).label('totalAreaInAcres'), Integer),
    ).join(
        SubProgram, Payment.sub_program_id == SubProgram.id
    ).filter(
        Payment.program_id == program_id,
        Payment.year.between(start_year, end_year),
        Payment.sub_sub_program_id == None  # noqa: Needed for SQLAlchemy
    ).group_by(
        Payment.state_code, SubProgram.name
    ).order_by(
        desc('totalPaymentInDollars')
    ))

    # Extract the column names
    state_total_values_by_sub_programs_column_names = [item['name'] for item in state_total_values_by_sub_programs_query.statement.column_descriptions]

    # Execute the query
    state_total_values_by_sub_programs_result = state_total_values_by_sub_programs_query.all()

    # Generate result dictionary
    state_total_values_by_sub_programs_dict = dict()

    for row in state_total_values_by_sub_programs_result:
        response_dict = dict(zip(state_total_values_by_sub_programs_column_names, row))
        state = response_dict['state']

        # Cleanup / renaming attributes
        del response_dict['state']
        response_dict["totalPaymentInPercentageNationwide"] = 0.0
        response_dict["totalPaymentInPercentageWithinState"] = 0.0
        response_dict["totalRecipientsInPercentageWithinState"] = 0.0
        response_dict["totalRecipientsInPercentageNationwide"] = 0.0
        response_dict["totalFarmsInPercentageWithinState"] = 0.0
        response_dict["totalFarmsInPercentageNationwide"] = 0.0
        response_dict["totalContractsInPercentageWithinState"] = 0.0
        response_dict["totalContractsInPercentageNationwide"] = 0.0
        response_dict["totalAreaInPercentageWithinState"] = 0.0
        response_dict["totalAreaInPercentageNationwide"] = 0.0
        response_dict["subSubPrograms"] = []

        # In CRP, exclude 'Total CRP' sub program from the response
        if program_name == TITLE_II_CRP_PROGRAM_NAME and response_dict['subProgramName'] != 'Total CRP':
            if state in state_total_values_by_sub_programs_dict:
                state_total_values_by_sub_programs_dict[state]["subPrograms"].append(response_dict)
            else:
                state_total_values_by_sub_programs_dict[state] = {"subPrograms": [response_dict]}

    # Get total values by sub programs
    total_values_by_sub_programs_query = (session.query(
        SubProgram.name.label('subProgramName'),
        func.sum(Payment.payment).label('totalPaymentInDollars'),
        func.cast(func.sum(Payment.recipient_count).label('totalRecipients'), Integer),
        func.cast(func.sum(Payment.farm_count).label('totalFarms'), Integer),
        func.cast(func.sum(Payment.contract_count).label('totalContracts'), Integer),
        func.cast(func.sum(Payment.base_acres).label('totalAreaInAcres'), Integer),
    ).join(
        SubProgram, Payment.sub_program_id == SubProgram.id
    ).filter(
        Payment.program_id == program_id,
        Payment.year.between(start_year, end_year),
        Payment.sub_sub_program_id == None  # noqa: Needed for SQLAlchemy
    ).group_by(
        SubProgram.name
    ).order_by(
        desc('totalPaymentInDollars')
    ))

    # Extract the column names
    total_values_by_sub_programs_column_names = [item['name'] for item in total_values_by_sub_programs_query.statement.column_descriptions]

    # Execute the query
    total_values_by_sub_programs_result = total_values_by_sub_programs_query.all()

    # Generate result dictionary
    total_values_by_sub_programs_dict = dict()

    for row in total_values_by_sub_programs_result:
        response_dict = dict(zip(total_values_by_sub_programs_column_names, row))
        sub_program_name = response_dict['subProgramName']

        # Cleanup / renaming attributes
        del response_dict['subProgramName']

        total_values_by_sub_programs_dict[sub_program_name] = response_dict

    # Get total values by sub-sub programs by state
    state_total_values_by_sub_sub_programs_query = (session.query(
        Payment.state_code.label('state'),
        SubSubProgram.name.label('subSubProgramName'),
        func.sum(Payment.payment).label('totalPaymentInDollars'),
        func.cast(func.sum(Payment.recipient_count).label('totalRecipients'), Integer),
        func.cast(func.sum(Payment.farm_count).label('totalFarms'), Integer),
        func.cast(func.sum(Payment.contract_count).label('totalContracts'), Integer),
        func.cast(func.sum(Payment.base_acres).label('totalAreaInAcres'), Integer),
    ).join(
        SubSubProgram, Payment.sub_sub_program_id == SubSubProgram.id
    ).filter(
        Payment.program_id == program_id,
        Payment.year.between(start_year, end_year)
    ).group_by(
        Payment.state_code, SubSubProgram.name
    ).order_by(
        desc('totalPaymentInDollars')
    ))

    # Extract the column names
    state_total_values_by_sub_sub_programs_column_names = [item['name'] for item in state_total_values_by_sub_sub_programs_query.statement.column_descriptions]

    # Execute the query
    state_total_values_by_sub_sub_programs_result = state_total_values_by_sub_sub_programs_query.all()

    # Generate result dictionary
    state_total_values_by_sub_sub_programs_dict = dict()

    for row in state_total_values_by_sub_sub_programs_result:
        response_dict = dict(zip(state_total_values_by_sub_sub_programs_column_names, row))
        state = response_dict['state']
        sub_sub_program_name = response_dict['subSubProgramName']

        # Cleanup / renaming attributes
        del response_dict['state']
        # del response_dict['subSubProgramName']

        response_dict["totalPaymentInPercentageNationwide"] = 0.0
        response_dict["totalPaymentInPercentageWithinState"] = 0.0
        response_dict["totalRecipientsInPercentageWithinState"] = 0.0
        response_dict["totalRecipientsInPercentageNationwide"] = 0.0
        response_dict["totalFarmsInPercentageWithinState"] = 0.0
        response_dict["totalFarmsInPercentageNationwide"] = 0.0
        response_dict["totalContractsInPercentageWithinState"] = 0.0
        response_dict["totalContractsInPercentageNationwide"] = 0.0
        response_dict["totalAreaInPercentageWithinState"] = 0.0
        response_dict["totalAreaInPercentageNationwide"] = 0.0

        if state in state_total_values_by_sub_sub_programs_dict:
            state_total_values_by_sub_sub_programs_dict[state].append({sub_sub_program_name: response_dict})
        else:
            state_total_values_by_sub_sub_programs_dict[state] = [{sub_sub_program_name: response_dict}]

    # Sort the sub-sub programs by alphabetical order of their names
    for state in state_total_values_by_sub_sub_programs_dict:
        state_total_values_by_sub_sub_programs_dict[state] = sorted(state_total_values_by_sub_sub_programs_dict[state], key=lambda x: list(x.keys())[0])

    # Get total values by sub-sub programs
    total_values_by_sub_sub_programs_query = (session.query(
        SubSubProgram.name.label('subSubProgramName'),
        func.sum(Payment.payment).label('totalPaymentInDollars'),
        func.cast(func.sum(Payment.recipient_count).label('totalRecipients'), Integer),
        func.cast(func.sum(Payment.farm_count).label('totalFarms'), Integer),
        func.cast(func.sum(Payment.contract_count).label('totalContracts'), Integer),
        func.cast(func.sum(Payment.base_acres).label('totalAreaInAcres'), Integer),
    ).join(
        SubSubProgram, Payment.sub_sub_program_id == SubSubProgram.id
    ).filter(
        Payment.program_id == program_id,
        Payment.year.between(start_year, end_year)
    ).group_by(
        SubSubProgram.name
    ).order_by(
        desc('totalPaymentInDollars')
    ))

    # Extract the column names
    total_values_by_sub_sub_programs_column_names = [item['name'] for item in total_values_by_sub_sub_programs_query.statement.column_descriptions]

    # Execute the query
    total_values_by_sub_sub_programs_result = total_values_by_sub_sub_programs_query.all()

    # Generate result dictionary
    total_values_by_sub_sub_programs_dict = dict()

    for row in total_values_by_sub_sub_programs_result:
        response_dict = dict(zip(total_values_by_sub_sub_programs_column_names, row))
        sub_sub_program_name = response_dict['subSubProgramName']

        # Cleanup / renaming attributes
        del response_dict['subSubProgramName']

        total_values_by_sub_sub_programs_dict[sub_sub_program_name] = response_dict

    # Total payment for the given period. Special handling for CRP, as its 'Total CRP' sub program contains the total values.
    if program_name != TITLE_II_CRP_PROGRAM_NAME:
        total_payments_subquery = session.query(func.sum(Payment.payment).label('totalPaymentInDollars')).filter(
            Payment.program_id == program_id,
            Payment.year.between(start_year, end_year),
            Payment.sub_sub_program_id == None  # noqa: Needed for SQLAlchemy
        )
    else:
        total_payments_subquery = session.query(func.sum(Payment.payment).label('totalPaymentInDollars')).filter(
            Payment.program_id == program_id,
            Payment.sub_program_id == total_crp_sub_program_id,
            Payment.year.between(start_year, end_year),
            Payment.sub_sub_program_id == None  # noqa: Needed for SQLAlchemy
        )
    nationwide_total_payment = total_payments_subquery.scalar()

    # Total recipients for the given period
    if program_name != TITLE_II_CRP_PROGRAM_NAME:
        total_recipients_subquery = session.query(func.sum(Payment.recipient_count).label('totalRecipients')).filter(
            Payment.program_id == program_id,
            Payment.year.between(start_year, end_year),
            Payment.sub_sub_program_id == None  # noqa: Needed for SQLAlchemy
        )
    else:
        total_recipients_subquery = session.query(func.sum(Payment.recipient_count).label('totalRecipients')).filter(
            Payment.program_id == program_id,
            Payment.sub_program_id == total_crp_sub_program_id,
            Payment.year.between(start_year, end_year),
            Payment.sub_sub_program_id == None  # noqa: Needed for SQLAlchemy
        )
    nationwide_total_recipients = total_recipients_subquery.scalar()

    # Total contracts for the given period
    if program_name != TITLE_II_CRP_PROGRAM_NAME:
        total_contracts_subquery = session.query(func.sum(Payment.contract_count).label('totalContracts')).filter(
            Payment.program_id == program_id,
            Payment.year.between(start_year, end_year),
            Payment.sub_sub_program_id == None  # noqa: Needed for SQLAlchemy
        )
    else:
        total_contracts_subquery = session.query(func.sum(Payment.contract_count).label('totalContracts')).filter(
            Payment.program_id == program_id,
            Payment.sub_program_id == total_crp_sub_program_id,
            Payment.year.between(start_year, end_year),
            Payment.sub_sub_program_id == None  # noqa: Needed for SQLAlchemy
        )
    nationwide_total_contracts = total_contracts_subquery.scalar()

    # Total farms for the given period
    if program_name != TITLE_II_CRP_PROGRAM_NAME:
        total_farms_subquery = session.query(func.sum(Payment.farm_count).label('totalFarms')).filter(
            Payment.program_id == program_id,
            Payment.year.between(start_year, end_year),
            Payment.sub_sub_program_id == None  # noqa: Needed for SQLAlchemy
        )
    else:
        total_farms_subquery = session.query(func.sum(Payment.farm_count).label('totalFarms')).filter(
            Payment.program_id == program_id,
            Payment.sub_program_id == total_crp_sub_program_id,
            Payment.year.between(start_year, end_year),
            Payment.sub_sub_program_id == None  # noqa: Needed for SQLAlchemy
        )
    nationwide_total_farms = total_farms_subquery.scalar()

    # Total area in acres for the given period
    if program_name != TITLE_II_CRP_PROGRAM_NAME:
        total_area_in_acres_subquery = session.query(func.sum(Payment.base_acres).label('totalAreaInAcres')).filter(
            Payment.program_id == program_id,
            Payment.year.between(start_year, end_year),
            Payment.sub_sub_program_id == None  # noqa: Needed for SQLAlchemy
        )
    else:
        total_area_in_acres_subquery = session.query(func.sum(Payment.base_acres).label('totalAreaInAcres')).filter(
            Payment.program_id == program_id,
            Payment.sub_program_id == total_crp_sub_program_id,
            Payment.year.between(start_year, end_year),
            Payment.sub_sub_program_id == None  # noqa: Needed for SQLAlchemy
        )
    nationwide_total_area_in_acres = total_area_in_acres_subquery.scalar()

    # Top-level query
    query = session.query(
        Payment.state_code.label('state'),
        func.sum(Payment.payment).label('totalPaymentInDollars'),
        func.cast(func.sum(Payment.recipient_count).label('totalRecipients'), Integer),
        func.cast(func.sum(Payment.farm_count).label('totalFarms'), Integer),
        func.cast(func.sum(Payment.contract_count).label('totalContracts'), Integer),
        func.cast(func.sum(Payment.base_acres).label('totalAreaInAcres'), Integer),
        (func.cast(func.sum(Payment.payment) / nationwide_total_payment * 100, Numeric(5, 2))).label('totalPaymentInPercentageNationwide'),
        (func.cast(func.sum(Payment.recipient_count) / nationwide_total_recipients * 100, Numeric(5, 2))).label('totalRecipientsInPercentageNationwide'),
        (func.cast(func.sum(Payment.farm_count) / nationwide_total_farms * 100, Numeric(5, 2))).label('totalFarmsInPercentageNationwide'),
        (func.cast(func.sum(Payment.contract_count) / nationwide_total_contracts * 100, Numeric(5, 2))).label('totalContractsInPercentageNationwide'),
        (func.cast(func.sum(Payment.base_acres) / nationwide_total_area_in_acres * 100, Numeric(5, 2))).label('totalAreaInPercentageNationwide')
    ).filter(
        Payment.program_id == program_id,
        Payment.year.between(start_year, end_year),
        Payment.sub_sub_program_id == None  # noqa: Needed for SQLAlchemy
    ).group_by(
        Payment.state_code
    ).order_by(
        desc('totalPaymentInDollars')
    )

    if program_name != TITLE_II_CRP_PROGRAM_NAME:
        query = query.filter(
            Payment.program_id == program_id,
            Payment.year.between(start_year, end_year),
            Payment.sub_sub_program_id == None  # noqa: Needed for SQLAlchemy
        )
    # In CRP, use the 'Total CRP' sub program to calculate the top-level total values
    else:
        query = query.filter(
            Payment.program_id == program_id,
            Payment.sub_program_id == total_crp_sub_program_id,
            Payment.year.between(start_year, end_year),
            Payment.sub_sub_program_id == None  # noqa: Needed for SQLAlchemy
        )

    # Extract the column names
    column_names = [item['name'] for item in query.statement.column_descriptions]

    # Execute the query
    result = query.all()

    # Generate result dictionary
    program_response_dict = dict()
    for row in result:
        response_dict = dict(zip(column_names, row))
        state = response_dict['state']
        program_response_dict[state] = response_dict

    # Complete the program response dictionary
    for state in program_response_dict:
        state_dict = program_response_dict[state]

        if state in state_practice_category_grouping_dict:
            state_dict.update(state_practice_category_grouping_dict[state])
        if "statutes" in state_dict:
            for statute in state_dict['statutes']:
                # skip statutes that have no totals entry yet
                if statute['statuteName'] not in total_payment_by_practice_category_grouping_dict:
                    continue

                for practice_category in state_total_payment_by_practice_categories_dict[state][statute['statuteName']]['practiceCategories']:
                    practice_category_name = practice_category['practiceCategoryName']

                    if practice_category_name in total_payment_by_practice_categories_dict:
                        practice_category['totalPaymentInPercentageNationwide'] = round(practice_category['totalPaymentInDollars'] / total_payment_by_practice_categories_dict[practice_category["practiceCategoryName"]]['totalPaymentInDollars'] * 100, 2)
                    practice_category['totalPaymentInPercentageWithinState'] = round(practice_category['totalPaymentInDollars'] / state_dict['totalPaymentInDollars'] * 100, 2)

                statute.update(state_total_payment_by_practice_categories_dict[state][statute['statuteName']])
                statute['totalPaymentInPercentageWithinState'] = round(statute['totalPaymentInDollars'] / state_dict['totalPaymentInDollars'] * 100, 2)
                statute['totalPaymentInPercentageNationwide'] = round(statute['totalPaymentInDollars'] / total_payment_by_practice_category_grouping_dict[statute['statuteName']] * 100, 2)

        if state in state_total_values_by_sub_programs_dict:
            state_dict.update(state_total_values_by_sub_programs_dict[state])

            for sub_program in state_dict["subPrograms"]:
                sub_program_name = sub_program["subProgramName"]
                if sub_program_name in total_values_by_sub_programs_dict:
                    __calculate_and_add_percentages(state_dict, sub_program, total_values_by_sub_programs_dict, sub_program_name)

                if sub_program_name in sub_programs_dict and "subSubPrograms" in sub_programs_dict[sub_program_name] and len(sub_programs_dict[sub_program_name]["subSubPrograms"]) > 0 and state in state_total_values_by_sub_sub_programs_dict:
                    for sub_sub_program_dict in state_total_values_by_sub_sub_programs_dict[state]:
                        for sub_sub_program_temp in sub_programs_dict[sub_program_name]["subSubPrograms"]:
                            sub_sub_program_name = list(sub_sub_program_dict.keys())[0]
                            sub_sub_program = sub_sub_program_dict[sub_sub_program_name]
                            if sub_sub_program_name == sub_sub_program_temp["subSubProgramName"]:
                                __calculate_and_add_percentages(state_dict, sub_sub_program, total_values_by_sub_sub_programs_dict, sub_sub_program_name)
                                sub_program["subSubPrograms"].append(sub_sub_program)
    # Create endpoint response dictionary
    endpoint_response_list = []
    for state in program_response_dict:
        endpoint_response_list.append(program_response_dict[state])
    response = {str(start_year) + "-" + str(end_year): endpoint_response_list}

    return response

def generate_title_ii_county_distribution_response(program_id, start_year, end_year, practice_code=None):
    session = Session()

    # Get program name
    program_name = session.query(Program.name).filter(Program.id == program_id).first()[0]

    total_crp_sub_program_id = None
    if program_name == TITLE_II_CRP_PROGRAM_NAME:
        # Find ID of the sub program with name 'Total CRP' for the program
        total_crp_sub_program_id = session.query(SubProgram.id).filter(SubProgram.program_id == program_id,
                                                                       SubProgram.name == 'Total CRP').first()[0]

    # Get sub programs for the program
    sub_programs_query = session.query(SubProgram.id.label('subProgramId'),
                                       SubProgram.name.label("subProgramName")
                                       ).filter(SubProgram.program_id == program_id)

    # Extract the column names
    sub_programs_column_names = [item['name'] for item in sub_programs_query.statement.column_descriptions]

    # Execute the query
    sub_programs_result = sub_programs_query.all()

    sub_programs_dict = dict()
    for row in sub_programs_result:
        response_dict = dict(zip(sub_programs_column_names, row))
        sub_program_name = response_dict['subProgramName']
        del response_dict['subProgramName']

        sub_programs_dict[sub_program_name] = response_dict

    # Get sub-sub programs for the sub program
    for sub_program_name in sub_programs_dict:

        sub_sub_programs_query = session.query(SubSubProgram.id.label('subSubProgramId'),
                                               SubSubProgram.name.label("subSubProgramName")
                                               ).filter(SubSubProgram.sub_program_id == sub_programs_dict[sub_program_name]['subProgramId'])

        # Extract the column names
        sub_sub_programs_column_names = [item['name'] for item in sub_sub_programs_query.statement.column_descriptions]

        # Execute the query
        sub_sub_programs_result = sub_sub_programs_query.all()

        sub_sub_programs_list = []
        for row in sub_sub_programs_result:
            response_dict = dict(zip(sub_sub_programs_column_names, row))
            sub_sub_programs_list.append(response_dict)

        sub_programs_dict[sub_program_name]["subSubPrograms"] = sub_sub_programs_list

    # Get practice categories for the program
    practice_categories_query = session.query(
        PracticeCategory.display_name.label('practiceCategoryName'),
        PracticeCategory.category_grouping.label('statuteName')
    ).filter(
        PracticeCategory.program_id == program_id
    )

    # Extract the column names
    practice_categories_column_names = [item['name'] for item in practice_categories_query.statement.column_descriptions]

    # Execute the query
    practice_categories_result = practice_categories_query.all()

    practice_categories_dict = dict()
    for row in practice_categories_result:
        response_dict = dict(zip(practice_categories_column_names, row))
        statute_name = response_dict['statuteName']

        # Cleanup / renaming attributes
        del response_dict['statuteName']

        response_dict["totalPaymentInDollars"] = 0.0
        response_dict["totalPaymentInPercentageNationwide"] = 0.0
        response_dict["totalPaymentInPercentageWithinState"] = 0.0

        if statute_name not in practice_categories_dict:
            practice_categories_dict[statute_name] = {'practiceCategories': [response_dict]}
        else:
            practice_categories_dict[statute_name]['practiceCategories'].append(response_dict)

    # Extract practice category groupings from the practice categories dict
    practice_category_groupings = list()
    for statute_name in practice_categories_dict:
        practice_category_groupings.append(statute_name)

    # Get total payment for each county based on practice category groupings
    county_total_payment_by_practice_category_grouping_query = (session.query(
        PaymentByCounty.county_fips_code.label('countyFips'),
        PracticeCategory.category_grouping.label('statuteName'),
        func.sum(PaymentByCounty.payment).label('totalPaymentInDollars')
    ).join(
        PracticeCategory, PaymentByCounty.practice_category_id == PracticeCategory.id
    ).filter(
        PaymentByCounty.program_id == program_id,
        PaymentByCounty.year.between(start_year, end_year),
        PracticeCategory.program_id == program_id
    ).group_by(
        PaymentByCounty.county_fips_code, PracticeCategory.category_grouping
    ).order_by(
        PaymentByCounty.county_fips_code, PracticeCategory.category_grouping
    ))

    # Extract the column names
    county_total_payment_by_practice_category_grouping_column_names = [item['name'] for item in county_total_payment_by_practice_category_grouping_query.statement.column_descriptions]

    # Execute the query
    county_total_payment_by_practice_category_grouping_result = county_total_payment_by_practice_category_grouping_query.all()

    # Create result dictionary
    county_practice_category_grouping_dict = dict()
    total_payment_by_practice_category_grouping_dict = dict()
    for row in county_total_payment_by_practice_category_grouping_result:
        response_dict = dict(zip(county_total_payment_by_practice_category_grouping_column_names, row))
        county = response_dict['countyFips']

        # Cleanup / renaming attributes
        del response_dict['countyFips']

        if county in county_practice_category_grouping_dict:
            county_practice_category_grouping_dict[county]["statutes"].append(response_dict)
        else:
            county_practice_category_grouping_dict[county] = {"statutes": [response_dict]}

        # Calculate total payment by practice category groupings
        if response_dict['statuteName'] in total_payment_by_practice_category_grouping_dict:
            total_payment_by_practice_category_grouping_dict[response_dict['statuteName']] += response_dict['totalPaymentInDollars'] or 0.00
        else:
            total_payment_by_practice_category_grouping_dict[response_dict['statuteName']] = response_dict['totalPaymentInDollars'] or 0.00

    # Add missing statutes with zero payment
    for county in county_practice_category_grouping_dict:
        practice_category_groupings_copy = practice_category_groupings.copy()

        for statute in county_practice_category_grouping_dict[county]["statutes"]:
            if statute["statuteName"] in practice_category_groupings_copy:
                practice_category_groupings_copy.remove(statute["statuteName"])

        for statute_name in practice_category_groupings_copy:
            county_practice_category_grouping_dict[county]["statutes"].append({
                "statuteName": statute_name,
                "totalPaymentInDollars": 0.0
            })

    # Get total payment by practice categories
    county_total_payment_by_practice_category_query = (session.query(
        PaymentByCounty.county_fips_code.label('countyFips'),
        PracticeCategory.display_name.label('practiceCategoryName'),
        PracticeCategory.category_grouping.label('statuteName'),
        func.sum(PaymentByCounty.payment).label('totalPaymentInDollars')
    ).join(
        PracticeCategory, PaymentByCounty.practice_category_id == PracticeCategory.id
    ).filter(
        PaymentByCounty.program_id == program_id,
        PaymentByCounty.year.between(start_year, end_year),
        PracticeCategory.program_id == program_id
    ).group_by(
        PaymentByCounty.county_fips_code, PracticeCategory.category_grouping, PracticeCategory.display_name
    ).order_by(
        PaymentByCounty.county_fips_code, PracticeCategory.category_grouping, PracticeCategory.display_name
    ))

    # Extract the column names
    county_total_payment_by_practice_categories_column_names = [item['name'] for item in county_total_payment_by_practice_category_query.statement.column_descriptions]

    # Execute the query
    county_total_payment_by_practice_categories_result = county_total_payment_by_practice_category_query.all()

    # Generate result dictionary
    county_total_payment_by_practice_categories_dict = dict()
    for row in county_total_payment_by_practice_categories_result:
        response_dict = dict(zip(county_total_payment_by_practice_categories_column_names, row))
        county = response_dict['countyFips']
        statute_name = response_dict['statuteName']

        # Cleanup / renaming attributes
        del response_dict['countyFips']
        del response_dict['statuteName']
        response_dict["totalPaymentInPercentageNationwide"] = 0.0
        response_dict["totalPaymentInPercentageWithinState"] = 0.0

        if county in county_total_payment_by_practice_categories_dict:
            if statute_name in county_total_payment_by_practice_categories_dict[county]:
                county_total_payment_by_practice_categories_dict[county][statute_name]['practiceCategories'].append(response_dict)
            else:
                county_total_payment_by_practice_categories_dict[county][statute_name] = {'practiceCategories': [response_dict]}
        else:
            county_total_payment_by_practice_categories_dict[county] = {statute_name: {'practiceCategories': [response_dict]}}

    # add missing practice categories with zero payment
    for county in county_total_payment_by_practice_categories_dict:

        for statute in county_total_payment_by_practice_categories_dict[county]:
            statute_dict = county_total_payment_by_practice_categories_dict[county][statute]
            for practice_category in practice_categories_dict[statute]['practiceCategories']:
                found = False
                for practice in statute_dict['practiceCategories']:
                    if practice['practiceCategoryName'] == practice_category['practiceCategoryName']:
                        found = True
                        break
                if not found:
                    statute_dict['practiceCategories'].append({
                        'practiceCategoryName': practice_category['practiceCategoryName'],
                        'totalPaymentInDollars': 0.0,
                        'totalPaymentInPercentageNationwide': 0.0,
                        'totalPaymentInPercentageWithinState': 0.0
                    })

        for statute_name in practice_categories_dict:
            if statute_name not in county_total_payment_by_practice_categories_dict[county]:
                county_total_payment_by_practice_categories_dict[county].update({statute_name: practice_categories_dict[statute_name]})

    for county in county_total_payment_by_practice_categories_dict:
        for statute in county_total_payment_by_practice_categories_dict[county]:
            county_total_payment_by_practice_categories_dict[county][statute]['practiceCategories'] = sorted(
                county_total_payment_by_practice_categories_dict[county][statute]['practiceCategories'],
                key=lambda x: x['totalPaymentInDollars'] if x['totalPaymentInDollars'] is not None else 0.00,
                reverse=True
            )

    # Get practice codes list, if provided in the request
    practice_codes_list = practice_code.split("|") if practice_code else []

    # Get total payment by practice codes
    county_total_payment_by_practice_code_query = (session.query(
        PaymentByCounty.county_fips_code.label('countyFips'),
        PracticeCategory.display_name.label('practiceCategoryName'),
        PaymentByCounty.practice_code.label('practiceCode'),
        Practice.name.label('practiceName'),
        func.sum(PaymentByCounty.payment).label('totalPaymentInDollars')
    ).join(
        PracticeCategory, PaymentByCounty.practice_category_id == PracticeCategory.id
    ).join(
        Practice, PaymentByCounty.practice_code == Practice.code
    ).filter(
        PaymentByCounty.program_id == program_id,
        PaymentByCounty.year.between(start_year, end_year),
        PracticeCategory.program_id == program_id,
        PaymentByCounty.practice_code.in_(practice_codes_list) if practice_codes_list else True
    ).group_by(
        PaymentByCounty.county_fips_code, PracticeCategory.display_name,
        PaymentByCounty.practice_code, Practice.name
    ).order_by(
        PaymentByCounty.county_fips_code, PracticeCategory.display_name, PaymentByCounty.practice_code
    ))

    # Extract the column names
    county_total_payment_by_practice_code_column_names = [item['name'] for item in county_total_payment_by_practice_code_query.statement.column_descriptions]

    # Execute the query
    county_total_payment_by_practice_code_result = county_total_payment_by_practice_code_query.all()

    # Generate result dictionary
    county_total_payment_by_practice_code_dict = dict()

    for row in county_total_payment_by_practice_code_result:
        response_dict = dict(zip(county_total_payment_by_practice_code_column_names, row))

        county = response_dict['countyFips']
        practice_category_name = response_dict['practiceCategoryName']
        response_dict['practiceName'] = str(response_dict['practiceName']) + ' (' + response_dict['practiceCode'] + ')'

        # Cleanup / renaming attributes
        del response_dict['countyFips']
        del response_dict['practiceCode']
        del response_dict['practiceCategoryName']

        if county in county_total_payment_by_practice_code_dict:
            if practice_category_name in county_total_payment_by_practice_code_dict[county]:
                county_total_payment_by_practice_code_dict[county][practice_category_name]['practices'].append(response_dict)
            else:
                county_total_payment_by_practice_code_dict[county][practice_category_name] = {'practices': [response_dict]}
        else:
            county_total_payment_by_practice_code_dict[county] = {practice_category_name: {'practices': [response_dict]}}

    for county in county_total_payment_by_practice_categories_dict:
        for statute in county_total_payment_by_practice_categories_dict[county]:
            for practice_category in county_total_payment_by_practice_categories_dict[county][statute]['practiceCategories']:
                if county in county_total_payment_by_practice_code_dict and practice_category['practiceCategoryName'] in county_total_payment_by_practice_code_dict[county]:
                    practice_category['practices'] = county_total_payment_by_practice_code_dict[county][practice_category['practiceCategoryName']]['practices']
                else:
                    practice_category['practices'] = []

    # Get sum of payment for the given period grouped by practice category
    total_payment_by_practice_categories_query = (session.query(
        PracticeCategory.display_name.label('practiceCategoryName'),
        func.sum(PaymentByCounty.payment).label('totalPaymentInDollars')
    ).join(
        PracticeCategory, PaymentByCounty.practice_category_id == PracticeCategory.id
    ).filter(
        PaymentByCounty.program_id == program_id,
        PaymentByCounty.year.between(start_year, end_year),
        PracticeCategory.program_id == program_id
    ).group_by(
        PracticeCategory.display_name
    ).order_by(
        desc('totalPaymentInDollars')
    ))

    # Extract the column names
    total_payment_by_practice_categories_column_names = [item['name'] for item in
                                                         total_payment_by_practice_categories_query.statement.column_descriptions]

    # Execute the query
    total_payment_by_practice_categories_result = total_payment_by_practice_categories_query.all()

    # Generate result dictionary
    total_payment_by_practice_categories_dict = dict()
    for row in total_payment_by_practice_categories_result:
        response_dict = dict(zip(total_payment_by_practice_categories_column_names, row))
        practice_category_name = response_dict['practiceCategoryName']

        # Cleanup / renaming attributes
        del response_dict['practiceCategoryName']

        total_payment_by_practice_categories_dict[practice_category_name] = response_dict

    # Get total values for by sub programs by state
    county_total_values_by_sub_programs_query = (session.query(
        PaymentByCounty.county_fips_code.label('countyFips'),
        SubProgram.name.label('subProgramName'),
        func.sum(PaymentByCounty.payment).label('totalPaymentInDollars'),
        func.cast(func.sum(PaymentByCounty.recipient_count).label('totalRecipients'), Integer),
        func.cast(func.sum(PaymentByCounty.farm_count).label('totalFarms'), Integer),
        func.cast(func.sum(PaymentByCounty.contract_count).label('totalContracts'), Integer),
        func.cast(func.sum(PaymentByCounty.base_acres).label('totalAreaInAcres'), Integer),
    ).join(
        SubProgram, PaymentByCounty.sub_program_id == SubProgram.id
    ).filter(
        PaymentByCounty.program_id == program_id,
        PaymentByCounty.year.between(start_year, end_year),
        PaymentByCounty.sub_sub_program_id == None  # noqa: Needed for SQLAlchemy
    ).group_by(
        PaymentByCounty.county_fips_code, SubProgram.name
    ).order_by(
        desc('totalPaymentInDollars')
    ))

    # Extract the column names
    county_total_values_by_sub_programs_column_names = [item['name'] for item in county_total_values_by_sub_programs_query.statement.column_descriptions]

    # Execute the query
    county_total_values_by_sub_programs_result = county_total_values_by_sub_programs_query.all()

    # Generate result dictionary
    county_total_values_by_sub_programs_dict = dict()

    for row in county_total_values_by_sub_programs_result:
        response_dict = dict(zip(county_total_values_by_sub_programs_column_names, row))
        county = response_dict['countyFips']

        # Cleanup / renaming attributes
        del response_dict['countyFips']
        response_dict["totalPaymentInPercentageNationwide"] = 0.0
        response_dict["totalPaymentInPercentageWithinState"] = 0.0
        response_dict["totalRecipientsInPercentageWithinState"] = 0.0
        response_dict["totalRecipientsInPercentageNationwide"] = 0.0
        response_dict["totalFarmsInPercentageWithinState"] = 0.0
        response_dict["totalFarmsInPercentageNationwide"] = 0.0
        response_dict["totalContractsInPercentageWithinState"] = 0.0
        response_dict["totalContractsInPercentageNationwide"] = 0.0
        response_dict["totalAreaInPercentageWithinState"] = 0.0
        response_dict["totalAreaInPercentageNationwide"] = 0.0
        response_dict["subSubPrograms"] = []

        # In CRP, exclude 'Total CRP' sub program from the response
        if program_name == TITLE_II_CRP_PROGRAM_NAME and response_dict['subProgramName'] != 'Total CRP':
            if county in county_total_values_by_sub_programs_dict:
                county_total_values_by_sub_programs_dict[county]["subPrograms"].append(response_dict)
            else:
                county_total_values_by_sub_programs_dict[county] = {"subPrograms": [response_dict]}

    # Get total values by sub programs
    total_values_by_sub_programs_query = (session.query(
        SubProgram.name.label('subProgramName'),
        func.sum(PaymentByCounty.payment).label('totalPaymentInDollars'),
        func.cast(func.sum(PaymentByCounty.recipient_count).label('totalRecipients'), Integer),
        func.cast(func.sum(PaymentByCounty.farm_count).label('totalFarms'), Integer),
        func.cast(func.sum(PaymentByCounty.contract_count).label('totalContracts'), Integer),
        func.cast(func.sum(PaymentByCounty.base_acres).label('totalAreaInAcres'), Integer),
    ).join(
        SubProgram, PaymentByCounty.sub_program_id == SubProgram.id
    ).filter(
        PaymentByCounty.program_id == program_id,
        PaymentByCounty.year.between(start_year, end_year),
        PaymentByCounty.sub_sub_program_id == None  # noqa: Needed for SQLAlchemy
    ).group_by(
        SubProgram.name
    ).order_by(
        desc('totalPaymentInDollars')
    ))

    # Extract the column names
    total_values_by_sub_programs_column_names = [item['name'] for item in total_values_by_sub_programs_query.statement.column_descriptions]

    # Execute the query
    total_values_by_sub_programs_result = total_values_by_sub_programs_query.all()

    # Generate result dictionary
    total_values_by_sub_programs_dict = dict()

    for row in total_values_by_sub_programs_result:
        response_dict = dict(zip(total_values_by_sub_programs_column_names, row))
        sub_program_name = response_dict['subProgramName']

        # Cleanup / renaming attributes
        del response_dict['subProgramName']

        total_values_by_sub_programs_dict[sub_program_name] = response_dict

    # Get total values by sub-sub programs by state
    county_total_values_by_sub_sub_programs_query = (session.query(
        PaymentByCounty.county_fips_code.label('countyFips'),
        SubSubProgram.name.label('subSubProgramName'),
        func.sum(PaymentByCounty.payment).label('totalPaymentInDollars'),
        func.cast(func.sum(PaymentByCounty.recipient_count).label('totalRecipients'), Integer),
        func.cast(func.sum(PaymentByCounty.farm_count).label('totalFarms'), Integer),
        func.cast(func.sum(PaymentByCounty.contract_count).label('totalContracts'), Integer),
        func.cast(func.sum(PaymentByCounty.base_acres).label('totalAreaInAcres'), Integer),
    ).join(
        SubSubProgram, PaymentByCounty.sub_sub_program_id == SubSubProgram.id
    ).filter(
        PaymentByCounty.program_id == program_id,
        PaymentByCounty.year.between(start_year, end_year)
    ).group_by(
        PaymentByCounty.county_fips_code, SubSubProgram.name
    ).order_by(
        desc('totalPaymentInDollars')
    ))

    # Extract the column names
    county_total_values_by_sub_sub_programs_column_names = [item['name'] for item in county_total_values_by_sub_sub_programs_query.statement.column_descriptions]

    # Execute the query
    county_total_values_by_sub_sub_programs_result = county_total_values_by_sub_sub_programs_query.all()

    # Generate result dictionary
    county_total_values_by_sub_sub_programs_dict = dict()

    for row in county_total_values_by_sub_sub_programs_result:
        response_dict = dict(zip(county_total_values_by_sub_sub_programs_column_names, row))
        county = response_dict['countyFips']
        sub_sub_program_name = response_dict['subSubProgramName']

        # Cleanup / renaming attributes
        del response_dict['countyFips']
        # del response_dict['subSubProgramName']

        response_dict["totalPaymentInPercentageNationwide"] = 0.0
        response_dict["totalPaymentInPercentageWithinState"] = 0.0
        response_dict["totalRecipientsInPercentageWithinState"] = 0.0
        response_dict["totalRecipientsInPercentageNationwide"] = 0.0
        response_dict["totalFarmsInPercentageWithinState"] = 0.0
        response_dict["totalFarmsInPercentageNationwide"] = 0.0
        response_dict["totalContractsInPercentageWithinState"] = 0.0
        response_dict["totalContractsInPercentageNationwide"] = 0.0
        response_dict["totalAreaInPercentageWithinState"] = 0.0
        response_dict["totalAreaInPercentageNationwide"] = 0.0

        if county in county_total_values_by_sub_sub_programs_dict:
            county_total_values_by_sub_sub_programs_dict[county].append({sub_sub_program_name: response_dict})
        else:
            county_total_values_by_sub_sub_programs_dict[county] = [{sub_sub_program_name: response_dict}]

    # Sort the sub-sub programs by alphabetical order of their names
    for county in county_total_values_by_sub_sub_programs_dict:
        county_total_values_by_sub_sub_programs_dict[county] = sorted(county_total_values_by_sub_sub_programs_dict[county], key=lambda x: list(x.keys())[0])

    # Get total values by sub-sub programs
    total_values_by_sub_sub_programs_query = (session.query(
        SubSubProgram.name.label('subSubProgramName'),
        func.sum(PaymentByCounty.payment).label('totalPaymentInDollars'),
        func.cast(func.sum(PaymentByCounty.recipient_count).label('totalRecipients'), Integer),
        func.cast(func.sum(PaymentByCounty.farm_count).label('totalFarms'), Integer),
        func.cast(func.sum(PaymentByCounty.contract_count).label('totalContracts'), Integer),
        func.cast(func.sum(PaymentByCounty.base_acres).label('totalAreaInAcres'), Integer),
    ).join(
        SubSubProgram, PaymentByCounty.sub_sub_program_id == SubSubProgram.id
    ).filter(
        PaymentByCounty.program_id == program_id,
        PaymentByCounty.year.between(start_year, end_year)
    ).group_by(
        SubSubProgram.name
    ).order_by(
        desc('totalPaymentInDollars')
    ))

    # Extract the column names
    total_values_by_sub_sub_programs_column_names = [item['name'] for item in total_values_by_sub_sub_programs_query.statement.column_descriptions]

    # Execute the query
    total_values_by_sub_sub_programs_result = total_values_by_sub_sub_programs_query.all()

    # Generate result dictionary
    total_values_by_sub_sub_programs_dict = dict()

    for row in total_values_by_sub_sub_programs_result:
        response_dict = dict(zip(total_values_by_sub_sub_programs_column_names, row))
        sub_sub_program_name = response_dict['subSubProgramName']

        # Cleanup / renaming attributes
        del response_dict['subSubProgramName']

        total_values_by_sub_sub_programs_dict[sub_sub_program_name] = response_dict

    # Total payment for the given period. Special handling for CRP, as its 'Total CRP' sub program contains the total values.
    if program_name != TITLE_II_CRP_PROGRAM_NAME:
        total_payments_subquery = session.query(func.sum(PaymentByCounty.payment).label('totalPaymentInDollars')).filter(
            PaymentByCounty.program_id == program_id,
            PaymentByCounty.year.between(start_year, end_year),
            PaymentByCounty.sub_sub_program_id == None  # noqa: Needed for SQLAlchemy
        )
    else:
        total_payments_subquery = session.query(func.sum(PaymentByCounty.payment).label('totalPaymentInDollars')).filter(
            PaymentByCounty.program_id == program_id,
            PaymentByCounty.sub_program_id == total_crp_sub_program_id,
            PaymentByCounty.year.between(start_year, end_year),
            PaymentByCounty.sub_sub_program_id == None  # noqa: Needed for SQLAlchemy
        )
    nationwide_total_payment = total_payments_subquery.scalar()

    # Total recipients for the given period
    if program_name != TITLE_II_CRP_PROGRAM_NAME:
        total_recipients_subquery = session.query(func.sum(PaymentByCounty.recipient_count).label('totalRecipients')).filter(
            PaymentByCounty.program_id == program_id,
            PaymentByCounty.year.between(start_year, end_year),
            PaymentByCounty.sub_sub_program_id == None  # noqa: Needed for SQLAlchemy
        )
    else:
        total_recipients_subquery = session.query(func.sum(PaymentByCounty.recipient_count).label('totalRecipients')).filter(
            PaymentByCounty.program_id == program_id,
            PaymentByCounty.sub_program_id == total_crp_sub_program_id,
            PaymentByCounty.year.between(start_year, end_year),
            PaymentByCounty.sub_sub_program_id == None  # noqa: Needed for SQLAlchemy
        )
    nationwide_total_recipients = total_recipients_subquery.scalar()

    # Total contracts for the given period
    if program_name != TITLE_II_CRP_PROGRAM_NAME:
        total_contracts_subquery = session.query(func.sum(PaymentByCounty.contract_count).label('totalContracts')).filter(
            PaymentByCounty.program_id == program_id,
            PaymentByCounty.year.between(start_year, end_year),
            PaymentByCounty.sub_sub_program_id == None  # noqa: Needed for SQLAlchemy
        )
    else:
        total_contracts_subquery = session.query(func.sum(PaymentByCounty.contract_count).label('totalContracts')).filter(
            PaymentByCounty.program_id == program_id,
            PaymentByCounty.sub_program_id == total_crp_sub_program_id,
            PaymentByCounty.year.between(start_year, end_year),
            PaymentByCounty.sub_sub_program_id == None  # noqa: Needed for SQLAlchemy
        )
    nationwide_total_contracts = total_contracts_subquery.scalar()

    # Total farms for the given period
    if program_name != TITLE_II_CRP_PROGRAM_NAME:
        total_farms_subquery = session.query(func.sum(PaymentByCounty.farm_count).label('totalFarms')).filter(
            PaymentByCounty.program_id == program_id,
            PaymentByCounty.year.between(start_year, end_year),
            PaymentByCounty.sub_sub_program_id == None  # noqa: Needed for SQLAlchemy
        )
    else:
        total_farms_subquery = session.query(func.sum(PaymentByCounty.farm_count).label('totalFarms')).filter(
            PaymentByCounty.program_id == program_id,
            PaymentByCounty.sub_program_id == total_crp_sub_program_id,
            PaymentByCounty.year.between(start_year, end_year),
            PaymentByCounty.sub_sub_program_id == None  # noqa: Needed for SQLAlchemy
        )
    nationwide_total_farms = total_farms_subquery.scalar()

    # Total area in acres for the given period
    if program_name != TITLE_II_CRP_PROGRAM_NAME:
        total_area_in_acres_subquery = session.query(func.sum(PaymentByCounty.base_acres).label('totalAreaInAcres')).filter(
            PaymentByCounty.program_id == program_id,
            PaymentByCounty.year.between(start_year, end_year),
            PaymentByCounty.sub_sub_program_id == None  # noqa: Needed for SQLAlchemy
        )
    else:
        total_area_in_acres_subquery = session.query(func.sum(PaymentByCounty.base_acres).label('totalAreaInAcres')).filter(
            PaymentByCounty.program_id == program_id,
            PaymentByCounty.sub_program_id == total_crp_sub_program_id,
            PaymentByCounty.year.between(start_year, end_year),
            PaymentByCounty.sub_sub_program_id == None  # noqa: Needed for SQLAlchemy
        )
    nationwide_total_area_in_acres = total_area_in_acres_subquery.scalar()

    # Top-level query
    query = session.query(
        PaymentByCounty.county_fips_code.label('countyFips'),
        County.name.label('countyName'),
        County.state_code.label('state'),
        func.sum(PaymentByCounty.payment).label('totalPaymentInDollars'),
        func.cast(func.sum(PaymentByCounty.recipient_count).label('totalRecipients'), Integer),
        func.cast(func.sum(PaymentByCounty.farm_count).label('totalFarms'), Integer),
        func.cast(func.sum(PaymentByCounty.contract_count).label('totalContracts'), Integer),
        func.cast(func.sum(PaymentByCounty.base_acres).label('totalAreaInAcres'), Integer),
        (func.cast(func.sum(PaymentByCounty.payment) / nationwide_total_payment * 100, Numeric(5, 2))).label(
            'totalPaymentInPercentageNationwide'),
        (func.cast(func.sum(PaymentByCounty.recipient_count) / nationwide_total_recipients * 100, Numeric(5, 2))).label(
            'totalRecipientsInPercentageNationwide'),
        (func.cast(func.sum(PaymentByCounty.farm_count) / nationwide_total_farms * 100, Numeric(5, 2))).label(
            'totalFarmsInPercentageNationwide'),
        (func.cast(func.sum(PaymentByCounty.contract_count) / nationwide_total_contracts * 100, Numeric(5, 2))).label(
            'totalContractsInPercentageNationwide'),
        (func.cast(func.sum(PaymentByCounty.base_acres) / nationwide_total_area_in_acres * 100, Numeric(5, 2))).label(
            'totalAreaInPercentageNationwide')
    ).outerjoin(
        County, PaymentByCounty.county_fips_code == County.fips_code
    ).filter(
        PaymentByCounty.program_id == program_id,
        PaymentByCounty.year.between(start_year, end_year),
        PaymentByCounty.sub_sub_program_id == None  # noqa: Needed for SQLAlchemy
    ).group_by(
        PaymentByCounty.county_fips_code, County.name, County.state_code
    ).order_by(
        desc('totalPaymentInDollars')
    )

    if program_name != TITLE_II_CRP_PROGRAM_NAME:
        query = query.filter(
            PaymentByCounty.program_id == program_id,
            PaymentByCounty.year.between(start_year, end_year),
            PaymentByCounty.sub_sub_program_id == None  # noqa: Needed for SQLAlchemy
        )
    # In CRP, use the 'Total CRP' sub program to calculate the top-level total values
    else:
        query = query.filter(
            PaymentByCounty.program_id == program_id,
            PaymentByCounty.sub_program_id == total_crp_sub_program_id,
            PaymentByCounty.year.between(start_year, end_year),
            PaymentByCounty.sub_sub_program_id == None  # noqa: Needed for SQLAlchemy
        )

    # Extract the column names
    column_names = [item['name'] for item in query.statement.column_descriptions]

    # Execute the query
    result = query.all()

    # Generate result dictionary
    program_response_dict = dict()
    for row in result:
        response_dict = dict(zip(column_names, row))
        county = response_dict['countyFips']
        program_response_dict[county] = response_dict

    # Complete the program response dictionary
    for county in program_response_dict:
        county_dict = program_response_dict[county]

        if county in county_practice_category_grouping_dict:
            county_dict.update(county_practice_category_grouping_dict[county])
        if "statutes" in county_dict:
            for statute in county_dict['statutes']:
                # skip statutes that have no totals entry yet
                if statute['statuteName'] not in total_payment_by_practice_category_grouping_dict:
                    continue

                for practice_category in county_total_payment_by_practice_categories_dict[county][statute['statuteName']]['practiceCategories']:
                    practice_category_name = practice_category['practiceCategoryName']

                    if practice_category_name in total_payment_by_practice_categories_dict:
                        practice_category['totalPaymentInPercentageNationwide'] = round(practice_category['totalPaymentInDollars'] / total_payment_by_practice_categories_dict[practice_category["practiceCategoryName"]]['totalPaymentInDollars'] * 100, 2)
                    practice_category['totalPaymentInPercentageWithinState'] = round(practice_category['totalPaymentInDollars'] / county_dict['totalPaymentInDollars'] * 100, 2)

                statute.update(county_total_payment_by_practice_categories_dict[county][statute['statuteName']])
                statute['totalPaymentInPercentageWithinState'] = round(statute['totalPaymentInDollars'] / county_dict['totalPaymentInDollars'] * 100, 2)
                statute['totalPaymentInPercentageNationwide'] = round(statute['totalPaymentInDollars'] / total_payment_by_practice_category_grouping_dict[statute['statuteName']] * 100, 2)

        if county in county_total_values_by_sub_programs_dict:
            county_dict.update(county_total_values_by_sub_programs_dict[county])

            for sub_program in county_dict["subPrograms"]:
                sub_program_name = sub_program["subProgramName"]
                if sub_program_name in total_values_by_sub_programs_dict:
                    __calculate_and_add_percentages(county_dict, sub_program, total_values_by_sub_programs_dict, sub_program_name)

                if sub_program_name in sub_programs_dict and "subSubPrograms" in sub_programs_dict[sub_program_name] and len(sub_programs_dict[sub_program_name]["subSubPrograms"]) > 0 and county in county_total_values_by_sub_sub_programs_dict:
                    for sub_sub_program_dict in county_total_values_by_sub_sub_programs_dict[county]:
                        for sub_sub_program_temp in sub_programs_dict[sub_program_name]["subSubPrograms"]:
                            sub_sub_program_name = list(sub_sub_program_dict.keys())[0]
                            sub_sub_program = sub_sub_program_dict[sub_sub_program_name]
                            if sub_sub_program_name == sub_sub_program_temp["subSubProgramName"]:
                                __calculate_and_add_percentages(county_dict, sub_sub_program, total_values_by_sub_sub_programs_dict, sub_sub_program_name)
                                sub_program["subSubPrograms"].append(sub_sub_program)
    # Create endpoint response dictionary
    endpoint_response_list = []
    for state in program_response_dict:
        endpoint_response_list.append(program_response_dict[state])
    response = {str(start_year) + "-" + str(end_year): endpoint_response_list}

    return response

def generate_title_xi_state_distribution_response(program_id, start_year, end_year):
    session = Session()

    num_years = end_year - start_year + 1

    # construct the query
    program_query = session.query(
        Payment.state_code.label('state'),
        Program.name.label('programName'),
        Payment.year.label('year'),
        Payment.base_acres.label('base_acres'),
        Payment.premium_policy_count.label('premium_policy_count'),
        Payment.liability_amount.label('liability_amount'),
        Payment.premium_amount.label('premium_amount'),
        Payment.premium_subsidy_amount.label('premium_subsidy_amount'),
        Payment.indemnity_amount.label('indemnity_amount'),
        Payment.farmer_premium_amount.label('farmer_premium_amount'),
        Payment.loss_ratio.label('loss_ratio'),
        Payment.net_farmer_benefit_amount.label('net_farmer_benefit_amount')).join(
        Program, Payment.program_id == Program.id).filter(
        Payment.program_id == program_id,
        Payment.year.between(start_year, end_year)
    )

    # execute the query
    program_result = program_query.all()

    # create dictionaries
    program_response_dict = defaultdict(list)
    year_dict = defaultdict(list)

    # aggregate data
    for record in program_result:
        year = str(record[2])
        state = record[0]
        base_acres = record[3]
        premium_policy_count = record[4]
        liability_amount = record[5]
        premium_amount = record[6]
        premium_subsidy_amount = record[7]
        indemnity_amount = record[8]
        farmer_premium_amount = record[9]
        loss_ratio = record[10]
        net_farmer_benefit_amount = record[11]

        year_dict[year].append({
            'state': state,
            'totalIndemnitiesInDollars': indemnity_amount,
            'totalPremiumInDollars': premium_amount,
            'totalPremiumSubsidyInDollars': premium_subsidy_amount,
            'totalFarmerPaidPremiumInDollars': farmer_premium_amount,
            'totalNetFarmerBenefitInDollars': net_farmer_benefit_amount,
            'totalPoliciesEarningPremium': premium_policy_count,
            'totalLiabilitiesInDollars': liability_amount,
            'totalInsuredAreaInAcres': base_acres,
            'lossRatio': loss_ratio
        })

    state_aggregate_dict = defaultdict(lambda: {
        'state': '',
        'totalIndemnitiesInDollars': 0,
        'totalPremiumInDollars': 0,
        'totalPremiumSubsidyInDollars': 0,
        'totalFarmerPaidPremiumInDollars': 0,
        'totalNetFarmerBenefitInDollars': 0,
        'totalPoliciesEarningPremium': 0,
        'totalLiabilitiesInDollars': 0,
        'totalInsuredAreaInAcres': 0,
        'averageLiabilitiesInDollars': 0,
        'averageInsuredAreaInAcres': 0,
        'lossRatio': 0,
        'subPrograms': []
    })

    # Loop through each year and aggregate data by state
    for year, records in year_dict.items():
        for record in records:
            state = record['state']

            # Sum the values across all years for each state
            state_aggregate_dict[state]['totalIndemnitiesInDollars'] += record['totalIndemnitiesInDollars']
            state_aggregate_dict[state]['totalPremiumInDollars'] += record['totalPremiumInDollars']
            state_aggregate_dict[state]['totalPremiumSubsidyInDollars'] += record['totalPremiumSubsidyInDollars']
            state_aggregate_dict[state]['totalFarmerPaidPremiumInDollars'] += record['totalFarmerPaidPremiumInDollars']
            state_aggregate_dict[state]['totalNetFarmerBenefitInDollars'] += record['totalNetFarmerBenefitInDollars']
            state_aggregate_dict[state]['totalPoliciesEarningPremium'] += record['totalPoliciesEarningPremium']
            state_aggregate_dict[state]['totalLiabilitiesInDollars'] += record['totalLiabilitiesInDollars']
            state_aggregate_dict[state]['totalInsuredAreaInAcres'] += record['totalInsuredAreaInAcres']

    # Calculate average loss ratio for each state
    for state, values in state_aggregate_dict.items():
        # Calculate average insured area in acres
        values['averageInsuredAreaInAcres'] = values['totalInsuredAreaInAcres'] / num_years
        del values['totalInsuredAreaInAcres']

        # Calculate average liabilities in dollars
        values['averageLiabilitiesInDollars'] = values['totalLiabilitiesInDollars'] / num_years
        del values['totalLiabilitiesInDollars']

        # Loss_ratio is indemnities / premium so create the average loss ratio
        values['lossRatio'] = values['totalIndemnitiesInDollars'] / values['totalPremiumInDollars']

        # round the loss ratio to 3 decimal places
        values['lossRatio'] = round(values['lossRatio'], 3)

    # # sort states by decreasing order of total payment in dollars
    # state_aggregate_dict = dict(state_aggregate_dict)
    # state_aggregate_dict = sorted(state_aggregate_dict.items(), key=lambda x: x[1]['totalIndemnitiesInDollars'],
    #                               reverse=True)

    # modify the structure of the output so the state goes inside the dictionary
    state_aggregate_dict = dict(state_aggregate_dict)

    # convert the data into the required format
    final_output = []
    for state, values in state_aggregate_dict.items():
        values['state'] = state  # add the state into the dictionary
        final_output.append(values)

    # Sort the final output based on totalIndemnitiesInDollars in reverse order
    final_output = sorted(final_output, key=lambda x: x['totalIndemnitiesInDollars'], reverse=True)

    # Add the total states data to the program_response_dict under the key 'TotalStates'
    program_response_dict[str(start_year) + '-' + str(end_year)] = final_output

    return program_response_dict

    # Add the total states data to the program_response_dict under the key 'TotalStates'
    program_response_dict[str(start_year) + '-' + str(end_year)] = state_aggregate_dict

    return program_response_dict


def __calculate_and_add_percentages(state_dict, entity_dict, total_values_dict, entity_name):
    if state_dict["totalPaymentInDollars"] is not None and state_dict["totalPaymentInDollars"] != 0:
        entity_dict["totalPaymentInPercentageWithinState"] = round(
            entity_dict["totalPaymentInDollars"] / state_dict["totalPaymentInDollars"] * 100, 2)
    if state_dict["totalRecipients"] is not None and state_dict["totalRecipients"] != 0:
        entity_dict["totalRecipientsInPercentageWithinState"] = round(
            entity_dict["totalRecipients"] / state_dict["totalRecipients"] * 100, 2)
    if state_dict["totalFarms"] is not None and state_dict["totalFarms"] != 0:
        entity_dict["totalFarmsInPercentageWithinState"] = round(
            entity_dict["totalFarms"] / state_dict["totalFarms"] * 100, 2)
    if state_dict["totalContracts"] is not None and state_dict["totalContracts"] != 0:
        entity_dict["totalContractsInPercentageWithinState"] = round(
            entity_dict["totalContracts"] / state_dict["totalContracts"] * 100, 2)
    if state_dict["totalAreaInAcres"] is not None and state_dict["totalAreaInAcres"] != 0:
        entity_dict["totalAreaInPercentageWithinState"] = round(
            entity_dict["totalAreaInAcres"] / state_dict["totalAreaInAcres"] * 100, 2)
    if total_values_dict[entity_name]["totalPaymentInDollars"] is not None and \
            total_values_dict[entity_name]["totalPaymentInDollars"] != 0:
        entity_dict["totalPaymentInPercentageNationwide"] = round(
            entity_dict["totalPaymentInDollars"] / total_values_dict[entity_name][
                "totalPaymentInDollars"] * 100, 2)
    if total_values_dict[entity_name]["totalRecipients"] is not None and \
            total_values_dict[entity_name]["totalRecipients"] != 0:
        entity_dict["totalRecipientsInPercentageNationwide"] = round(
            entity_dict["totalRecipients"] / total_values_dict[entity_name][
                "totalRecipients"] * 100, 2)
    if total_values_dict[entity_name]["totalFarms"] is not None and \
            total_values_dict[entity_name]["totalFarms"] != 0:
        entity_dict["totalFarmsInPercentageNationwide"] = round(
            entity_dict["totalFarms"] / total_values_dict[entity_name]["totalFarms"] * 100, 2)
    if total_values_dict[entity_name]["totalContracts"] is not None and \
            total_values_dict[entity_name]["totalContracts"] != 0:
        entity_dict["totalContractsInPercentageNationwide"] = round(
            entity_dict["totalContracts"] / total_values_dict[entity_name]["totalContracts"] * 100,
            2)
    if total_values_dict[entity_name]["totalAreaInAcres"] is not None and \
            total_values_dict[entity_name]["totalAreaInAcres"] != 0:
        entity_dict["totalAreaInPercentageNationwide"] = round(
            entity_dict["totalAreaInAcres"] / total_values_dict[entity_name][
                "totalAreaInAcres"] * 100, 2)


def generate_title_ii_summary_response(program_id, start_year, end_year):
    session = Session()

    # Get program name
    program_name = session.query(Program.name).filter(Program.id == program_id).first()[0]

    total_crp_sub_program_id = None
    if program_name == TITLE_II_CRP_PROGRAM_NAME:
        # Find ID of the sub program with name 'Total CRP' for the program
        total_crp_sub_program_id = session.query(SubProgram.id).filter(SubProgram.program_id == program_id,
                                                                       SubProgram.name == 'Total CRP').first()[0]

    # Calculate total values for the given period
    total_values_query = (session.query(func.sum(Payment.payment).label('totalPaymentInDollars'),
                                        func.cast(func.sum(Payment.recipient_count).label('totalRecipients'), Integer),
                                        func.cast(func.sum(Payment.farm_count).label('totalFarms'), Integer),
                                        func.cast(func.sum(Payment.contract_count).label('totalContracts'), Integer),
                                        func.cast(func.sum(Payment.base_acres).label('totalAreaInAcres'), Integer)))

    if program_name != TITLE_II_CRP_PROGRAM_NAME:
        total_values_query = total_values_query.filter(
            Payment.program_id == program_id,
            Payment.year.between(start_year, end_year),
            Payment.sub_sub_program_id == None  # noqa: Needed for SQLAlchemy
        )
    # In CRP, use the 'Total CRP' sub program to calculate the top-level total values
    else:
        total_values_query = total_values_query.filter(
            Payment.program_id == program_id,
            Payment.sub_program_id == total_crp_sub_program_id,
            Payment.year.between(start_year, end_year),
            Payment.sub_sub_program_id == None  # noqa: Needed for SQLAlchemy
        )

    # Extract the column names
    total_values_column_names = [item['name'] for item in total_values_query.statement.column_descriptions]

    # Execute the query
    total_values_result = total_values_query.all()

    # Generate result dictionary
    total_values_dict = dict()

    for row in total_values_result:
        response_dict = dict(zip(total_values_column_names, row))
        total_values_dict = response_dict

    # Get sub programs for the program
    sub_programs_query = session.query(
        SubProgram.name.label('subProgramName'),
        SubProgram.id.label('subProgramId')
    ).filter(SubProgram.program_id == program_id)

    # Extract the column names
    sub_programs_column_names = [item['name'] for item in sub_programs_query.statement.column_descriptions]

    # Execute the query
    sub_programs_result = sub_programs_query.all()

    sub_programs_dict = dict()

    for row in sub_programs_result:
        response_dict = dict(zip(sub_programs_column_names, row))

        # In CRP, exclude 'Total CRP' sub program from the response
        if program_name == TITLE_II_CRP_PROGRAM_NAME and response_dict['subProgramName'] != 'Total CRP':
            response_dict["totalPaymentInDollars"] = 0.0
            response_dict["totalPaymentInPercentage"] = 0.0
            sub_program_name = response_dict['subProgramName']
            sub_programs_dict[sub_program_name] = response_dict

    # Construct the program total subquery
    program_subquery_total_payment = (session.query(func.sum(Payment.payment))
                                      .filter(Payment.program_id == program_id,
                                              Payment.year.between(start_year, end_year))
                                      .label('totalPaymentInDollars'))

    # Get total values by sub programs
    total_values_by_sub_programs_query = (session.query(
        SubProgram.name.label('subProgramName'),
        func.sum(Payment.payment).label('totalPaymentInDollars'),
        func.cast(func.sum(Payment.recipient_count).label('totalRecipients'), Integer),
        func.cast(func.sum(Payment.farm_count).label('totalFarms'), Integer),
        func.cast(func.sum(Payment.contract_count).label('totalContracts'), Integer),
        func.cast(func.sum(Payment.base_acres).label('totalAreaInAcres'), Integer),
        (func.cast(func.sum(Payment.payment) / program_subquery_total_payment * 100, Numeric(5, 2))).label(
            'totalPaymentInPercentage'),

    ).join(
        SubProgram, Payment.sub_program_id == SubProgram.id
    ).filter(
        Payment.program_id == program_id,
        Payment.year.between(start_year, end_year),
        Payment.sub_sub_program_id == None  # noqa: Needed for SQLAlchemy
    ).group_by(
        SubProgram.name
    ))

    # Extract the column names
    total_values_by_sub_programs_column_names = [item['name'] for item in total_values_by_sub_programs_query.statement.column_descriptions]

    # Execute the query
    total_values_by_sub_programs_result = total_values_by_sub_programs_query.all()

    # Generate result dictionary
    total_values_by_sub_programs_dict = dict()

    for row in total_values_by_sub_programs_result:
        response_dict = dict(zip(total_values_by_sub_programs_column_names, row))
        sub_program_name = response_dict['subProgramName']

        # In CRP, exclude 'Total CRP' sub program from the response
        if program_name == TITLE_II_CRP_PROGRAM_NAME and response_dict['subProgramName'] != 'Total CRP':
            # Cleanup / renaming attributes
            del response_dict['subProgramName']
            total_values_by_sub_programs_dict[sub_program_name] = response_dict

    for sub_program_name in sub_programs_dict:
        # Get sub-sub programs for the sub program
        sub_sub_programs_query = session.query(
            SubSubProgram.name.label('subSubProgramName'),
            SubSubProgram.id.label('subSubProgramId')
        ).filter(
            SubSubProgram.sub_program_id == sub_programs_dict[sub_program_name]['subProgramId']
        )

        # Extract the column names
        sub_sub_programs_column_names = [item['name'] for item in sub_sub_programs_query.statement.column_descriptions]

        # Execute the query
        sub_sub_programs_result = sub_sub_programs_query.all()

        sub_programs_dict[sub_program_name]["subSubPrograms"] = list()
        for row in sub_sub_programs_result:
            response_dict = dict(zip(sub_sub_programs_column_names, row))
            response_dict["totalPaymentInDollars"] = 0.0
            response_dict["totalPaymentInPercentage"] = 0.0
            sub_programs_dict[sub_program_name]["subSubPrograms"].append(response_dict)

    # Get total values by sub-sub programs
    total_values_by_sub_sub_programs_query = (session.query(
        SubSubProgram.name.label('subSubProgramName'),
        func.sum(Payment.payment).label('totalPaymentInDollars'),
        func.cast(func.sum(Payment.recipient_count).label('totalRecipients'), Integer),
        func.cast(func.sum(Payment.farm_count).label('totalFarms'), Integer),
        func.cast(func.sum(Payment.contract_count).label('totalContracts'), Integer),
        func.cast(func.sum(Payment.base_acres).label('totalAreaInAcres'), Integer),
    ).join(
        SubSubProgram, Payment.sub_sub_program_id == SubSubProgram.id
    ).filter(
        Payment.program_id == program_id,
        Payment.year.between(start_year, end_year)
    ).group_by(
        SubSubProgram.name
    ))

    # Extract the column names
    total_values_by_sub_sub_programs_column_names = [item['name'] for item in total_values_by_sub_sub_programs_query.statement.column_descriptions]

    # Execute the query
    total_values_by_sub_sub_programs_result = total_values_by_sub_sub_programs_query.all()

    # Generate result dictionary
    total_values_by_sub_sub_programs_dict = dict()

    for row in total_values_by_sub_sub_programs_result:
        response_dict = dict(zip(total_values_by_sub_sub_programs_column_names, row))
        sub_sub_program_name = response_dict['subSubProgramName']

        # Cleanup / renaming attributes
        del response_dict['subSubProgramName']

        total_values_by_sub_sub_programs_dict[sub_sub_program_name] = response_dict

    # Get practice categories for the program
    practice_categories_query = session.query(
        PracticeCategory.display_name.label('practiceCategoryName'),
        PracticeCategory.category_grouping.label('statuteName')
    ).filter(
        PracticeCategory.program_id == program_id
    )

    # Extract the column names
    practice_categories_column_names = [item['name'] for item in
                                        practice_categories_query.statement.column_descriptions]

    # Execute the query
    practice_categories_result = practice_categories_query.all()

    practice_categories_dict = dict()
    for row in practice_categories_result:
        response_dict = dict(zip(practice_categories_column_names, row))
        statute_name = response_dict['statuteName']

        # Cleanup / renaming attributes
        del response_dict['statuteName']

        response_dict["totalPaymentInDollars"] = 0.0
        response_dict["totalPaymentInPercentage"] = 0.0

        if statute_name not in practice_categories_dict:
            practice_categories_dict[statute_name] = {'practiceCategories': [response_dict]}
        else:
            practice_categories_dict[statute_name]['practiceCategories'].append(response_dict)

    # Get total payment by practice category groupings
    total_payment_by_practice_category_grouping_query = (session.query(
        PracticeCategory.category_grouping.label('statuteName'),
        func.sum(Payment.payment).label('totalPaymentInDollars')
    ).join(
        PracticeCategory, Payment.practice_category_id == PracticeCategory.id
    ).filter(
        Payment.program_id == program_id,
        Payment.year.between(start_year, end_year),
        PracticeCategory.program_id == program_id
    ).group_by(
        PracticeCategory.category_grouping,
    ))

    # Extract the column names
    total_payment_by_practice_category_grouping_column_names = [item['name'] for item in total_payment_by_practice_category_grouping_query.statement.column_descriptions]

    # Execute the query
    total_payment_by_practice_category_grouping_result = total_payment_by_practice_category_grouping_query.all()

    # Generate result dictionary
    total_payment_by_practice_category_grouping_dict = dict()
    total_payment_all_practice_category_groupings = 0
    for row in total_payment_by_practice_category_grouping_result:
        response_dict = dict(zip(total_payment_by_practice_category_grouping_column_names, row))
        statute_name = response_dict['statuteName']
        total_payment_all_practice_category_groupings += response_dict['totalPaymentInDollars']

        # Cleanup / renaming attributes
        del response_dict['statuteName']

        total_payment_by_practice_category_grouping_dict[statute_name] = response_dict

    for statute_name in total_payment_by_practice_category_grouping_dict:
        total_payment_by_practice_category_grouping_dict[statute_name]['totalPaymentInPercentage'] = round(total_payment_by_practice_category_grouping_dict[statute_name]['totalPaymentInDollars'] / total_payment_all_practice_category_groupings * 100, 2)

    # Get total payment by practice categories
    total_payment_by_practice_categories_query = (session.query(
        PracticeCategory.display_name.label('practiceCategoryName'),
        PracticeCategory.category_grouping.label('statuteName'),
        func.sum(Payment.payment).label('totalPaymentInDollars')
    ).join(
        PracticeCategory, Payment.practice_category_id == PracticeCategory.id
    ).filter(
        Payment.program_id == program_id,
        Payment.year.between(start_year, end_year),
        PracticeCategory.program_id == program_id
    ).group_by(
        PracticeCategory.category_grouping, PracticeCategory.display_name
    ).order_by(
        desc('totalPaymentInDollars')
    ))

    # Extract the column names
    total_payment_by_practice_categories_column_names = [item['name'] for item in
                                                         total_payment_by_practice_categories_query.statement.column_descriptions]

    # Execute the query
    total_payment_by_practice_categories_result = total_payment_by_practice_categories_query.all()

    # Generate result dictionary
    total_payment_by_practice_categories_dict = dict()
    for row in total_payment_by_practice_categories_result:
        response_dict = dict(zip(total_payment_by_practice_categories_column_names, row))
        statute_name = response_dict['statuteName']

        # Cleanup / renaming attributes
        del response_dict['statuteName']

        if statute_name not in total_payment_by_practice_categories_dict:
            total_payment_by_practice_categories_dict[statute_name] = {'practiceCategories': [response_dict]}
        else:
            total_payment_by_practice_categories_dict[statute_name]['practiceCategories'].append(response_dict)

    for statute_name in total_payment_by_practice_categories_dict:
        for practice_category in total_payment_by_practice_categories_dict[statute_name]['practiceCategories']:
            practice_category['totalPaymentInPercentage'] = round(practice_category['totalPaymentInDollars'] / total_payment_by_practice_category_grouping_dict[statute_name]['totalPaymentInDollars'] * 100, 2)

    # Add missing practice categories with zero payment
    for statute_name in practice_categories_dict:
        # skip statutes that have no totals entry yet
        if statute_name not in total_payment_by_practice_categories_dict:
            continue

        for practice in practice_categories_dict[statute_name]['practiceCategories']:
            found = False
            for practice_category in total_payment_by_practice_categories_dict[statute_name]['practiceCategories']:
                if practice['practiceCategoryName'] == practice_category['practiceCategoryName']:
                    found = True
                    break
            if not found:
                total_payment_by_practice_categories_dict[statute_name]['practiceCategories'].append(practice)

    statutes_list = list()
    for statute_name in total_payment_by_practice_categories_dict:
        statutes_list.append({"statuteName": statute_name,
                              "practiceCategories": total_payment_by_practice_categories_dict[statute_name]['practiceCategories'],
                              "totalPaymentInDollars": total_payment_by_practice_category_grouping_dict[statute_name]['totalPaymentInDollars'],
                              "totalPaymentInPercentage": total_payment_by_practice_category_grouping_dict[statute_name]['totalPaymentInPercentage']})
    sub_programs_list = list()
    for sub_program_name in sub_programs_dict:
        del sub_programs_dict[sub_program_name]["subProgramId"]  # Remove subProgramId from the response
        if sub_program_name in total_values_by_sub_programs_dict:
            sub_programs_dict[sub_program_name].update(total_values_by_sub_programs_dict[sub_program_name])
        for sub_sub_program in sub_programs_dict[sub_program_name]["subSubPrograms"]:
            del sub_sub_program["subSubProgramId"]  # Remove subSubProgramId from the response
            sub_sub_program_name = sub_sub_program["subSubProgramName"]
            if sub_sub_program_name in total_values_by_sub_sub_programs_dict:
                total_values_by_sub_sub_programs_dict[sub_sub_program_name]["totalPaymentInPercentage"] = round(total_values_by_sub_sub_programs_dict[sub_sub_program_name]["totalPaymentInDollars"] / total_values_by_sub_programs_dict[sub_program_name]["totalPaymentInDollars"] * 100, 2)
                sub_sub_program.update(total_values_by_sub_sub_programs_dict[sub_sub_program_name])

        # Sort sub-sub programs by total payment in descending order
        if len(sub_programs_dict[sub_program_name]["subSubPrograms"]) > 0:
            sub_programs_dict[sub_program_name]["subSubPrograms"] = sorted(sub_programs_dict[sub_program_name]["subSubPrograms"], key=lambda x: x['totalPaymentInDollars'], reverse=True)

        sub_programs_list.append(sub_programs_dict[sub_program_name])

    # Sort the sub programs by total payment in descending order
    sub_programs_list = sorted(sub_programs_list, key=lambda x: x['totalPaymentInDollars'], reverse=True)

    response = {"startYear": start_year, "endYear": end_year, **total_values_dict, "statutes": statutes_list, "subPrograms": sub_programs_list}
    return response


def generate_title_ii_practice_names_response(program_id, start_year, end_year):

    session = Session()

    # Construct the query
    query = (
        session.query(
            Payment.practice_code,
            func.concat(Practice.name, ' (', Payment.practice_code, ')').label('practice_name_with_code'),
            Payment.year
        )
        .join(Practice, Practice.code == Payment.practice_code)
        .filter(
            Payment.program_id == program_id,
            Payment.year.between(start_year, end_year),
            Payment.practice_code.isnot(None)
        )
        .group_by(Payment.year, Payment.practice_code, Practice.name)
        .order_by(Payment.year, Payment.practice_code)
        .distinct(Payment.year, Payment.practice_code)
    )

    # Execute the query
    result = query.all()

    # Extract column names
    column_names = [item['name'] for item in query.statement.column_descriptions]

    # Generate result dictionary
    practice_names_response = dict()
    practice_names_for_start_to_end_year = dict()

    for row in result:
        row_dict = dict(zip(column_names, row))

        if str(row_dict["year"]) not in practice_names_response:
            practice_names_response[str(row_dict["year"])] = []
        practice_names_response[str(row_dict["year"])].append(row_dict["practice_name_with_code"])

        practice_names_for_start_to_end_year[row_dict["practice_code"]] = row_dict["practice_name_with_code"]

    # Sort practice_names_for_start_to_end_year by practice code
    practice_names_for_start_to_end_year = dict(sorted(practice_names_for_start_to_end_year.items(), key=lambda item: item[0]))

    # Add the list of practice names for the entire period
    practice_names_response[str(start_year) + "-" + str(end_year)] = list(practice_names_for_start_to_end_year.values())

    return practice_names_response


def generate_title_xi_summary_response(program_id, start_year, end_year):
    session = Session()

    num_years = end_year - start_year + 1

    # construct the query
    program_query = session.query(
        Payment.state_code.label('state'),
        Program.name.label('programName'),
        Payment.year.label('year'),
        Payment.base_acres.label('base_acres'),
        Payment.premium_policy_count.label('premium_policy_count'),
        Payment.liability_amount.label('liability_amount'),
        Payment.premium_amount.label('premium_amount'),
        Payment.premium_subsidy_amount.label('premium_subsidy_amount'),
        Payment.indemnity_amount.label('indemnity_amount'),
        Payment.farmer_premium_amount.label('farmer_premium_amount'),
        Payment.loss_ratio.label('loss_ratio'),
        Payment.net_farmer_benefit_amount.label('net_farmer_benefit_amount')).join(
        Program, Payment.program_id == Program.id).filter(
        Payment.program_id == program_id,
        Payment.year.between(start_year, end_year)
    )

    # execute the query
    program_result = program_query.all()

    # calculate how many unique states are in the data
    states = set()
    for record in program_result:
        state = record[0]  # Assuming state is the first column in the result
        states.add(state)

        # Calculate the number of unique states
    num_unique_states = len(states)

    # aggregate dictionary for summing
    aggregate_dict = {
        'titleName': TITLE_XI_NAME,
        'startYear': start_year,
        'endYear': end_year,
        'totalIndemnitiesInDollars': 0,
        'totalPremiumInDollars': 0,
        'totalPremiumSubsidyInDollars': 0,
        'totalFarmerPaidPremiumInDollars': 0,
        'totalNetFarmerBenefitInDollars': 0,
        'totalPoliciesEarningPremium': 0,
        'totalLiabilitiesInDollars': 0,
        'totalInsuredAreaInAcres': 0,
        'averageLiabilitiesInDollars': 0,
        'averageInsuredAreaInAcres': 0,
        'lossRatio': 0,
        'subPrograms': []
    }

    # Aggregate data for all columns
    for record in program_result:
        base_acres = record[3] or 0
        premium_policy_count = record[4] or 0
        liability_amount = record[5] or 0
        premium_amount = record[6] or 0
        premium_subsidy_amount = record[7] or 0
        indemnity_amount = record[8] or 0
        farmer_premium_amount = record[9] or 0
        loss_ratio = record[10]
        net_farmer_benefit_amount = record[11] or 0

        # Aggregate sums for each field
        aggregate_dict['totalIndemnitiesInDollars'] += indemnity_amount
        aggregate_dict['totalPremiumInDollars'] += premium_amount
        aggregate_dict['totalPremiumSubsidyInDollars'] += premium_subsidy_amount
        aggregate_dict['totalFarmerPaidPremiumInDollars'] += farmer_premium_amount
        aggregate_dict['totalNetFarmerBenefitInDollars'] += net_farmer_benefit_amount
        aggregate_dict['totalLiabilitiesInDollars'] += liability_amount
        aggregate_dict['totalInsuredAreaInAcres'] += base_acres
        aggregate_dict['totalPoliciesEarningPremium'] += premium_policy_count

    # Final calculations
    # Calculate average liabilities and insured area across years
    if num_years > 0:
        aggregate_dict['averageLiabilitiesInDollars'] = aggregate_dict['totalLiabilitiesInDollars'] \
                                                        / num_years / num_unique_states
        aggregate_dict['averageInsuredAreaInAcres'] = aggregate_dict['totalInsuredAreaInAcres'] \
                                                      / num_years / num_unique_states

    # make average values to have two decimal points
    aggregate_dict['averageLiabilitiesInDollars'] = round(aggregate_dict['averageLiabilitiesInDollars'], 2)
    aggregate_dict['averageInsuredAreaInAcres'] = round(aggregate_dict['averageInsuredAreaInAcres'], 2)

    # Loss_ratio is indemnities / premium so create the average loss ratio
    aggregate_dict['lossRatio'] = aggregate_dict['totalIndemnitiesInDollars'] / aggregate_dict['totalPremiumInDollars']

    # round the loss ratio to 3 decimal places
    aggregate_dict['lossRatio'] = round(aggregate_dict['lossRatio'], 3)

    # remove unnecessary entry
    del aggregate_dict['totalInsuredAreaInAcres']
    del aggregate_dict['totalLiabilitiesInDollars']

    return aggregate_dict

def titles_title_xi_crop_insurance_commodities():
    min_year, max_year = cfg.TITLE_I_START_YEAR, cfg.TITLE_I_END_YEAR
    start_year = request.args.get('start_year', type=int, default=min_year)
    end_year = request.args.get('end_year', type=int, default=max_year)

    program_id = get_program_id(TITLE_XI_CROP_INSURANCE_PROGRAM_NAME)

    session = Session()

    allowed_names = {
        name for name in cfg.COMMODITIES
        if name != "Commodities Not Listed"
    }

    rows = (
        session.query(
            PaymentByCounty.year,
            Commodity.code,
            Commodity.name,
            Commodity.abbreviation,
        )
        .join(Commodity, PaymentByCounty.commodity_code == Commodity.code)
        .filter(
            PaymentByCounty.year.isnot(None),
            PaymentByCounty.program_id == program_id,
            PaymentByCounty.year.between(start_year, end_year),
            )
        .group_by(
            PaymentByCounty.year,
            Commodity.code,
            Commodity.name,
            Commodity.abbreviation,
        )
        .order_by(
            PaymentByCounty.year,
            Commodity.name,
        )
        .all()
    )

    grouped = defaultdict(lambda: {"allowed": [], "other": False})

    for year, code, name, abbrev in rows:
        year = str(year)

        if name in allowed_names:
            grouped[year]["allowed"].append((code, name, abbrev))
        else:
            grouped[year]["other"] = True

    result = {}

    for year, data in grouped.items():
        items = []
        for code, name, abbrev in data["allowed"]:
            items.append({
                "commodityCode": code,
                "commodityName": name,
                "commodityAbbrev": abbrev
            })

        if data.get("other"):
            items.append({
                "commodityCode": 8888,
                "commodityName": "Commodities Not Listed",
                "commodityAbbrev": "UNLST"
            })

        result[year] = items
    if result:
        years = sorted(int(y) for y in result.keys())
        commodities = {}
        for year in years:
            for commodity in result[str(year)]:
                key = commodity["commodityCode"]
                commodities[key] = commodity
        start, end = years[0], years[-1]
        result[f"{start}-{end}"] = list(commodities.values())

    return result

def countries_commodities_search(countrycode=None):
    # TODO - implement year filter for the CSVs and then later the database
    # We should determine if we want one common year filter or if each API should have it's own
    min_year, max_year = cfg.SOYBEAN_STORYBOARD_START_YEAR, cfg.SOYBEAN_STORYBOARD_END_YEAR
    start_year = request.args.get('start_year', type=int, default=min_year)
    end_year = request.args.get('end_year', type=int, default=max_year)

    pork_poultry_demand_data = {}
    if countrycode is not None and countrycode.lower() == 'cn':
        pork_poultry_demand_csv = os.path.join(SOYBEANS_POLICY_DATA_PATH, COMMODITY_DEMAND_DATA_CSV)
        pork_poultry_demand_df = pd.read_csv(pork_poultry_demand_csv)
        pork_poultry_demand_df = pork_poultry_demand_df.replace({pd.NA: None, float('nan'): None})
        pork_poultry_demand_df['Year'] =  pork_poultry_demand_df['Year'].astype(str)
        pork_poultry_demand_data = pork_poultry_demand_df.set_index('Year').to_dict(orient='index')
    return pork_poultry_demand_data

def countries_socioeconomic_search(countrycode=None):
    # TODO - implement year filter for the CSVs and then later the database
    # We should determine if we want one common year filter or if each API should have it's own
    min_year, max_year = cfg.SOYBEAN_STORYBOARD_START_YEAR, cfg.SOYBEAN_STORYBOARD_END_YEAR
    start_year = request.args.get('start_year', type=int, default=min_year)
    end_year = request.args.get('end_year', type=int, default=max_year)

    socioeconomic_data = {}
    if countrycode is not None and countrycode.lower() == 'cn':
        socioeconomic_csv = os.path.join(SOYBEANS_POLICY_DATA_PATH, SOCIOECONOMIC_DATA_CSV)
        socioeconomic_df = pd.read_csv(socioeconomic_csv)
        socioeconomic_df = socioeconomic_df.replace({pd.NA: None, float('nan'): None})
        socioeconomic_df['Year'] =  socioeconomic_df['Year'].astype(str)
        socioeconomic_data = socioeconomic_df.set_index('Year').to_dict(orient='index')
    return socioeconomic_data

def countries_marketbalance_search():
    # TODO - implement year filter for the CSVs and then later the database
    # We should determine if we want one common year filter or if each API should have it's own
    min_year, max_year = cfg.SOYBEAN_STORYBOARD_START_YEAR, cfg.SOYBEAN_STORYBOARD_END_YEAR
    start_year = request.args.get('start_year', type=int, default=min_year)
    end_year = request.args.get('end_year', type=int, default=max_year)

    marketbalance_csv = os.path.join(SOYBEANS_POLICY_DATA_PATH, MARKETBALANCE_DATA_CSV)
    marketbalance_df = pd.read_csv(marketbalance_csv)
    marketbalance_df = marketbalance_df.replace({pd.NA: None, float('nan'): None})

    result = {}
    for year, year_df in marketbalance_df.groupby('Year'):
        year_list = []

        # Group by Country within that year
        for (country, code), country_df in year_df.groupby(['country', 'code']):
            # Convert commodity rows into a list of dictionaries
            # Drop country/year info so it's not in the list of commodity information
            commodities = country_df.drop(columns=['Year', 'country', 'code']).to_dict(orient='records')

            # 6. Build the country object
            country_obj = {
                "country": country,
                "code": code,
                "commodity": commodities
            }
            year_list.append(country_obj)

        # Assign the list to the specific year key
        result[str(year)] = year_list

    return result

def countries_plantedacres_search(countrycode=None):
    # We should determine if we want one common year filter or if each API should have it's own
    min_year, max_year = cfg.SOYBEAN_STORYBOARD_START_YEAR, cfg.SOYBEAN_STORYBOARD_END_YEAR

    filter_csv = False
    if request.args.get('start_year') is not None and request.args.get('end_year') is not None:
        filter_csv = True
    start_year = request.args.get('start_year', type=int, default=min_year)
    end_year = request.args.get('end_year', type=int, default=max_year)

    country = "United States"
    countryCode = "US"
    idType = "fips"
    level = "county"
    levelCodeColumn = "State County Code"
    nameColumn = "County"
    soybeans_df = None

    if countrycode is not None and countrycode.lower() == 'us':
        soybeans_planted_json = os.path.join(SOYBEANS_POLICY_DATA_PATH, US_PLANTED_ACRES_DATA_JSON)
        soybeans_planted_csv = os.path.join(SOYBEANS_POLICY_DATA_PATH, US_PLANTED_ACRES_DATA_CSV)
        # Only read the CSV if we are filtering over years
        if filter_csv:
            soybeans_df = pd.read_csv(soybeans_planted_csv)
            soybeans_df = soybeans_df[soybeans_df["Year"].between(start_year, end_year)]
            soybeans_df = soybeans_df.replace({pd.NA: None, float('nan'): None})
        
    elif countrycode is not None and countrycode.lower() == 'br':
        soybeans_planted_json = os.path.join(SOYBEANS_POLICY_DATA_PATH, BR_PLANTED_ACRES_DATA_JSON)
        soybeans_planted_csv = os.path.join(SOYBEANS_POLICY_DATA_PATH, BR_PLANTED_ACRES_DATA_CSV)

        # Only read the CSV if we are filtering over years
        if filter_csv:
            soybeans_df = pd.read_csv(soybeans_planted_csv)
            soybeans_df = soybeans_df[soybeans_df["Year"].between(start_year, end_year)]
            soybeans_df = soybeans_df[(soybeans_df["Attribute"] == "Harvested Area")]
            soybeans_df = soybeans_df.replace({pd.NA: None, float('nan'): None})

        levelCodeColumn = "MunicipioID"
        nameColumn = "Municipio&UF"
        level = "municipality"
        idType = "ibge"
        countryCode = "BR"
        country = "Brazil"

    if filter_csv:
        final_output = {}

        for year, group in soybeans_df.groupby('Year'):
            year_key = str(year)
            commodity_name = "soybeans"
            planted_acres = []

            for _, row in group.iterrows():
                raw_name = html.unescape(str(row[nameColumn])).title()
                display_name = raw_name if level != "county" or "County" in raw_name else f"{raw_name} County"
                if level == "county":
                    fips_code = str(row[levelCodeColumn]).zfill(5)
                else:
                    fips_code = str(row[levelCodeColumn])

                total_acres = float(row['Total Planted Acres'])

                # Convert Hectares to Acres
                if countrycode.lower() == "br":
                    total_acres *= 2.47105

                planted_acres.append({
                    "id": fips_code,
                    "idType": idType,
                    "level": level,
                    "name": display_name,
                    "totalAcres": total_acres
                })

            final_output[year_key] = {
                "country": country,
                "code": countryCode,
                "commodity": commodity_name,
                "plantedAcres": planted_acres
        }
        return final_output
    else:
        with open(soybeans_planted_json, 'rb') as soybeans_planted_acres:
            file_data = soybeans_planted_acres.read()

        response = Response(file_data, mimetype='application/json')
        response.headers['Content-Encoding'] = 'gzip'

        print("Return zipped response")

        return response

def countries_plantedacres_summary_search(countrycode=None):
    # TODO - implement year filter for the CSVs and then later the database
    # We should determine if we want one common year filter or if each API should have it's own
    min_year, max_year = cfg.SOYBEAN_STORYBOARD_START_YEAR, cfg.SOYBEAN_STORYBOARD_END_YEAR
    start_year = request.args.get('start_year', type=int, default=min_year)
    end_year = request.args.get('end_year', type=int, default=max_year)

    year_col = "Year"
    state_col = "State"
    acres_col = "Total Planted Acres"
    final_output = {}
    state_totals = None
    if countrycode is not None and countrycode.lower() == 'us':
        soybeans_planted_csv = os.path.join(SOYBEANS_POLICY_DATA_PATH, US_PLANTED_ACRES_DATA_CSV)
        soybeans_df = pd.read_csv(soybeans_planted_csv)
        target_years = [2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025]
        soybeans_df = soybeans_df[(soybeans_df["Year"].isin(target_years))]
        soybeans_df = soybeans_df.replace({pd.NA: None, float('nan'): None})


        # Group by year and state, sum acres, then reset index
        state_totals = (
            soybeans_df.groupby([year_col, state_col])[acres_col]
            .sum()
            .round(2)
            .reset_index()
        )
    elif countrycode is not None and countrycode.lower() == "br":
        state_col = "Estado"
        soybeans_planted_csv = os.path.join(SOYBEANS_POLICY_DATA_PATH, BR_PLANTED_ACRES_DATA_CSV)
        target_years = [2005, 2006, 2007, 2008, 2009, 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019,
                        2020, 2021, 2022, 2023, 2024]
        soybeans_df = pd.read_csv(soybeans_planted_csv)
        soybeans_df = soybeans_df[(soybeans_df["Year"].isin(target_years)) & (soybeans_df["Attribute"] == "Harvested Area")]
        soybeans_df = soybeans_df.replace({pd.NA: None, float('nan'): None})

        # Mapping file to map Municipality to States
        municipality_mapping_csv = os.path.join(SOYBEANS_POLICY_DATA_PATH, BR_MUNICIPALITY_MAPPING_CSV)
        mapping_df = pd.read_csv(municipality_mapping_csv)

        soybeans_df = soybeans_df.merge(mapping_df[["MunicipioID", "Estado"]], on="MunicipioID", how="left")

        # Warn about any MunicipioIDs that didn't match
        unmatched = soybeans_df[soybeans_df["Estado"].isna()]["MunicipioID"].unique()
        if len(unmatched):
            print(f"Warning: {len(unmatched)} unmatched MunicipioID(s): {unmatched}")
        else:
            print("none unmatched")

        # Group by year and state, sum acres, then reset index
        state_totals = (
            soybeans_df.groupby([year_col, state_col])[acres_col]
            .sum()
            .mul(2.47105)
            .round(2)
            .reset_index()
        )
    if state_totals is not None:
        for year, group in state_totals.groupby(year_col):
            state_list = [
                {"state": row[state_col], "totalAcres": row[acres_col]}
                for _, row in group.iterrows()
            ]
            national_total = round(group[acres_col].sum(), 2)
            final_output[str(year)] = {
                "national_total": national_total,
                "states": state_list,
            }

    return final_output

def countries_exports_search():
    # set the file path
    soybean_exports_data = os.path.join(SOYBEANS_POLICY_DATA_PATH, SOYBEAN_EXPORTS_JSON)

    # open file
    with open(soybean_exports_data, 'r') as exports_data:
        file_data = exports_data.read()

        # parse file
        data_json = json.loads(file_data, object_pairs_hook=OrderedDict)

        return data_json
