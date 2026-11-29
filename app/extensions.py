from flask_cors import CORS
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy

# Extensions are initialized inside the application factory.
db = SQLAlchemy()
migrate = Migrate()
cors = CORS()
