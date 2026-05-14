"""Count all registered routes from the live server."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'ui'))
os.chdir(os.path.join(os.path.dirname(__file__), '..'))
import mainnet_api_server as s
app = s.create_app()
routes = set()
for rule in app.url_map.iter_rules():
    methods = ','.join(sorted(rule.methods - {'OPTIONS', 'HEAD'}))
    routes.add(f"{rule.rule:55s} [{methods}]")
print(f"Total unique route registrations: {len(routes)}")
for r in sorted(routes):
    print(r)
