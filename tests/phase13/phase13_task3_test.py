from production_secret_environment_binding import bind_environment_variable_reference
r=bind_environment_variable_reference(credential_ref="wp-prod",environment="production",env_var_name="WORDPRESS_TOKEN",env_var_present=True)
assert r["binding_state"]=="READY" and r["secret_value_persisted"] is False
print("PHASE13_TASK_03_ENV_BINDING = PASS")