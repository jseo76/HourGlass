"""
Azure Functions entry point.

The plan defines `app = func.FunctionApp()` separately in each office file. The
Functions v2 Python model only loads ONE FunctionApp from function_app.py, so each
office module exposes a Blueprint (`bp`) and is registered here. Function names,
routes and triggers are unchanged from the plan.
"""
import azure.functions as func

from db_state_synchronizer import bp as db_sync_bp
from lead_generation_functions import bp as lead_gen_bp
from legal_documents_functions import bp as legal_docs_bp
from office_a_sourcing_functions import bp as office_a_bp
from office_b_sales_functions import bp as office_b_bp
from office_c_engineering_functions import bp as office_c_bp
from office_d_training_functions import bp as office_d_bp

app = func.FunctionApp()
app.register_functions(office_a_bp)
app.register_functions(office_b_bp)
app.register_functions(office_c_bp)
app.register_functions(office_d_bp)
app.register_functions(db_sync_bp)
app.register_functions(legal_docs_bp)
app.register_functions(lead_gen_bp)
