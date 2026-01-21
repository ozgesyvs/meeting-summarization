# wsgi.py

from app import create_app, db

# 1) build your app
app = create_app()

# 2) (optional) auto-create your tables at startup
#    —– only if you really want to; in production you might prefer Alembic instead
with app.app_context():
    db.create_all()

# 3) expose a module-level variable named "application" (or "app") for your WSGI server
application = app

# 4) still allow “python wsgi.py” for local dev
if __name__ == "__main__":
    # you can tweak host/port/debug here if you like
    application.run()
