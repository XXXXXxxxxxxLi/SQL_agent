-- 只执行一次；密码必须与 .env 的 DB_DSN 一致
CREATE ROLE agent_readonly LOGIN PASSWORD 'localdev123';

GRANT CONNECT ON DATABASE agent_bi TO agent_readonly;
GRANT USAGE ON SCHEMA public TO agent_readonly;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO agent_readonly;

ALTER DEFAULT PRIVILEGES IN SCHEMA public
    GRANT SELECT ON TABLES TO agent_readonly;
