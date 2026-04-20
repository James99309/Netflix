--
-- PostgreSQL database dump
--

-- Dumped from database version 14.19 (Homebrew)
-- Dumped by pg_dump version 16.9 (Homebrew)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

ALTER TABLE IF EXISTS ONLY public.work_units DROP CONSTRAINT IF EXISTS work_units_parent_id_fkey;
ALTER TABLE IF EXISTS ONLY public.work_orders DROP CONSTRAINT IF EXISTS work_orders_project_id_fkey;
ALTER TABLE IF EXISTS ONLY public.work_order_maintenance_items DROP CONSTRAINT IF EXISTS work_order_maintenance_items_order_id_fkey;
ALTER TABLE IF EXISTS ONLY public.work_order_history DROP CONSTRAINT IF EXISTS work_order_history_order_id_fkey;
ALTER TABLE IF EXISTS ONLY public.work_order_alarm_items DROP CONSTRAINT IF EXISTS work_order_alarm_items_order_id_fkey;
ALTER TABLE IF EXISTS ONLY public.work_order_alarm_items DROP CONSTRAINT IF EXISTS work_order_alarm_items_device_id_fkey;
ALTER TABLE IF EXISTS ONLY public.work_order_alarm_items DROP CONSTRAINT IF EXISTS work_order_alarm_items_alarm_id_fkey;
ALTER TABLE IF EXISTS ONLY public.user_login_logs DROP CONSTRAINT IF EXISTS user_login_logs_user_id_fkey;
ALTER TABLE IF EXISTS ONLY public.talkie_reports DROP CONSTRAINT IF EXISTS talkie_reports_project_id_fkey;
ALTER TABLE IF EXISTS ONLY public.talkie_reports DROP CONSTRAINT IF EXISTS talkie_reports_device_id_fkey;
ALTER TABLE IF EXISTS ONLY public.systems DROP CONSTRAINT IF EXISTS systems_project_id_fkey;
ALTER TABLE IF EXISTS ONLY public.service_accounts DROP CONSTRAINT IF EXISTS service_accounts_project_id_fkey;
ALTER TABLE IF EXISTS ONLY public.recordings DROP CONSTRAINT IF EXISTS recordings_project_id_fkey;
ALTER TABLE IF EXISTS ONLY public.recordings DROP CONSTRAINT IF EXISTS recordings_personnel_id_fkey;
ALTER TABLE IF EXISTS ONLY public.recordings DROP CONSTRAINT IF EXISTS recordings_device_id_fkey;
ALTER TABLE IF EXISTS ONLY public.projects DROP CONSTRAINT IF EXISTS projects_operating_unit_id_fkey;
ALTER TABLE IF EXISTS ONLY public.projects DROP CONSTRAINT IF EXISTS projects_engineering_unit_id_fkey;
ALTER TABLE IF EXISTS ONLY public.project_maintenance_users DROP CONSTRAINT IF EXISTS project_maintenance_users_user_id_fkey;
ALTER TABLE IF EXISTS ONLY public.project_maintenance_users DROP CONSTRAINT IF EXISTS project_maintenance_users_project_id_fkey;
ALTER TABLE IF EXISTS ONLY public.project_engineering_users DROP CONSTRAINT IF EXISTS project_engineering_users_user_id_fkey;
ALTER TABLE IF EXISTS ONLY public.project_engineering_users DROP CONSTRAINT IF EXISTS project_engineering_users_project_id_fkey;
ALTER TABLE IF EXISTS ONLY public.project_contact_users DROP CONSTRAINT IF EXISTS project_contact_users_user_id_fkey;
ALTER TABLE IF EXISTS ONLY public.project_contact_users DROP CONSTRAINT IF EXISTS project_contact_users_project_id_fkey;
ALTER TABLE IF EXISTS ONLY public.personnel DROP CONSTRAINT IF EXISTS personnel_project_id_fkey;
ALTER TABLE IF EXISTS ONLY public.personnel DROP CONSTRAINT IF EXISTS personnel_floor_id_fkey;
ALTER TABLE IF EXISTS ONLY public.personnel DROP CONSTRAINT IF EXISTS personnel_bound_device_id_fkey;
ALTER TABLE IF EXISTS ONLY public.personnel DROP CONSTRAINT IF EXISTS personnel_area_id_fkey;
ALTER TABLE IF EXISTS ONLY public.patrol_tasks DROP CONSTRAINT IF EXISTS patrol_tasks_route_id_fkey;
ALTER TABLE IF EXISTS ONLY public.patrol_tasks DROP CONSTRAINT IF EXISTS patrol_tasks_project_id_fkey;
ALTER TABLE IF EXISTS ONLY public.patrol_tasks DROP CONSTRAINT IF EXISTS patrol_tasks_plan_id_fkey;
ALTER TABLE IF EXISTS ONLY public.patrol_routes DROP CONSTRAINT IF EXISTS patrol_routes_project_id_fkey;
ALTER TABLE IF EXISTS ONLY public.patrol_route_points DROP CONSTRAINT IF EXISTS patrol_route_points_route_id_fkey;
ALTER TABLE IF EXISTS ONLY public.patrol_route_points DROP CONSTRAINT IF EXISTS patrol_route_points_checkpoint_id_fkey;
ALTER TABLE IF EXISTS ONLY public.patrol_plans DROP CONSTRAINT IF EXISTS patrol_plans_route_id_fkey;
ALTER TABLE IF EXISTS ONLY public.patrol_plans DROP CONSTRAINT IF EXISTS patrol_plans_project_id_fkey;
ALTER TABLE IF EXISTS ONLY public.patrol_exceptions DROP CONSTRAINT IF EXISTS patrol_exceptions_task_id_fkey;
ALTER TABLE IF EXISTS ONLY public.patrol_exceptions DROP CONSTRAINT IF EXISTS patrol_exceptions_resolved_by_fkey;
ALTER TABLE IF EXISTS ONLY public.patrol_exceptions DROP CONSTRAINT IF EXISTS patrol_exceptions_reporter_id_fkey;
ALTER TABLE IF EXISTS ONLY public.patrol_exceptions DROP CONSTRAINT IF EXISTS patrol_exceptions_floor_id_fkey;
ALTER TABLE IF EXISTS ONLY public.patrol_exceptions DROP CONSTRAINT IF EXISTS patrol_exceptions_area_id_fkey;
ALTER TABLE IF EXISTS ONLY public.patrol_checkpoints DROP CONSTRAINT IF EXISTS patrol_checkpoints_project_id_fkey;
ALTER TABLE IF EXISTS ONLY public.patrol_checkpoints DROP CONSTRAINT IF EXISTS patrol_checkpoints_floor_id_fkey;
ALTER TABLE IF EXISTS ONLY public.patrol_checkpoints DROP CONSTRAINT IF EXISTS patrol_checkpoints_area_id_fkey;
ALTER TABLE IF EXISTS ONLY public.patrol_checkins DROP CONSTRAINT IF EXISTS patrol_checkins_task_id_fkey;
ALTER TABLE IF EXISTS ONLY public.patrol_checkins DROP CONSTRAINT IF EXISTS patrol_checkins_personnel_id_fkey;
ALTER TABLE IF EXISTS ONLY public.patrol_checkins DROP CONSTRAINT IF EXISTS patrol_checkins_exception_id_fkey;
ALTER TABLE IF EXISTS ONLY public.patrol_checkins DROP CONSTRAINT IF EXISTS patrol_checkins_device_id_fkey;
ALTER TABLE IF EXISTS ONLY public.patrol_checkins DROP CONSTRAINT IF EXISTS patrol_checkins_checkpoint_id_fkey;
ALTER TABLE IF EXISTS ONLY public.operation_logs DROP CONSTRAINT IF EXISTS operation_logs_user_id_fkey;
ALTER TABLE IF EXISTS ONLY public.notifications DROP CONSTRAINT IF EXISTS notifications_user_id_fkey;
ALTER TABLE IF EXISTS ONLY public.floors DROP CONSTRAINT IF EXISTS floors_project_id_fkey;
ALTER TABLE IF EXISTS ONLY public.floors DROP CONSTRAINT IF EXISTS floors_area_id_fkey;
ALTER TABLE IF EXISTS ONLY public.users DROP CONSTRAINT IF EXISTS fk_users_work_unit;
ALTER TABLE IF EXISTS ONLY public.drivers DROP CONSTRAINT IF EXISTS drivers_uploaded_by_fkey;
ALTER TABLE IF EXISTS ONLY public.driver_targets DROP CONSTRAINT IF EXISTS driver_targets_edge_sa_id_fkey;
ALTER TABLE IF EXISTS ONLY public.driver_targets DROP CONSTRAINT IF EXISTS driver_targets_desired_driver_id_fkey;
ALTER TABLE IF EXISTS ONLY public.driver_targets DROP CONSTRAINT IF EXISTS driver_targets_assigned_by_fkey;
ALTER TABLE IF EXISTS ONLY public.driver_targets DROP CONSTRAINT IF EXISTS driver_targets_applied_driver_id_fkey;
ALTER TABLE IF EXISTS ONLY public.driver_params DROP CONSTRAINT IF EXISTS driver_params_driver_id_fkey;
ALTER TABLE IF EXISTS ONLY public.driver_alarm_codes DROP CONSTRAINT IF EXISTS driver_alarm_codes_driver_id_fkey;
ALTER TABLE IF EXISTS ONLY public.devices DROP CONSTRAINT IF EXISTS devices_system_id_fkey;
ALTER TABLE IF EXISTS ONLY public.devices DROP CONSTRAINT IF EXISTS devices_project_id_fkey;
ALTER TABLE IF EXISTS ONLY public.devices DROP CONSTRAINT IF EXISTS devices_product_type_id_fkey;
ALTER TABLE IF EXISTS ONLY public.devices DROP CONSTRAINT IF EXISTS devices_parent_id_fkey;
ALTER TABLE IF EXISTS ONLY public.devices DROP CONSTRAINT IF EXISTS devices_floor_id_fkey;
ALTER TABLE IF EXISTS ONLY public.devices DROP CONSTRAINT IF EXISTS devices_area_id_fkey;
ALTER TABLE IF EXISTS ONLY public.device_bindings DROP CONSTRAINT IF EXISTS device_bindings_personnel_id_fkey;
ALTER TABLE IF EXISTS ONLY public.device_bindings DROP CONSTRAINT IF EXISTS device_bindings_device_id_fkey;
ALTER TABLE IF EXISTS ONLY public.departments DROP CONSTRAINT IF EXISTS departments_project_id_fkey;
ALTER TABLE IF EXISTS ONLY public.areas DROP CONSTRAINT IF EXISTS areas_project_id_fkey;
ALTER TABLE IF EXISTS ONLY public.alarms DROP CONSTRAINT IF EXISTS alarms_project_id_fkey;
ALTER TABLE IF EXISTS ONLY public.alarms DROP CONSTRAINT IF EXISTS alarms_handled_by_fkey;
ALTER TABLE IF EXISTS ONLY public.alarms DROP CONSTRAINT IF EXISTS alarms_floor_id_fkey;
ALTER TABLE IF EXISTS ONLY public.alarms DROP CONSTRAINT IF EXISTS alarms_device_id_fkey;
ALTER TABLE IF EXISTS ONLY public.alarms DROP CONSTRAINT IF EXISTS alarms_area_id_fkey;
DROP INDEX IF EXISTS public.uq_work_orders_order_no;
DROP INDEX IF EXISTS public.uq_users_email_active;
DROP INDEX IF EXISTS public.uq_users_account_active;
DROP INDEX IF EXISTS public.uq_systems_code_active;
DROP INDEX IF EXISTS public.uq_service_accounts_name_active;
DROP INDEX IF EXISTS public.uq_projects_code_active;
DROP INDEX IF EXISTS public.uq_patrol_tasks_plan_date;
DROP INDEX IF EXISTS public.uq_drivers_name_version_active;
DROP INDEX IF EXISTS public.uq_devices_code_active;
DROP INDEX IF EXISTS public.uq_alarms_active_per_device;
DROP INDEX IF EXISTS public.ix_talkie_reports_reported_at;
DROP INDEX IF EXISTS public.ix_talkie_reports_project_id;
DROP INDEX IF EXISTS public.ix_talkie_reports_device_id;
DROP INDEX IF EXISTS public.ix_talkie_reports_device_code;
DROP INDEX IF EXISTS public.ix_drivers_sha256;
DROP INDEX IF EXISTS public.ix_drivers_name;
DROP INDEX IF EXISTS public.ix_driver_targets_edge_sa_id;
DROP INDEX IF EXISTS public.ix_driver_targets_driver_name;
DROP INDEX IF EXISTS public.ix_driver_params_driver_id;
DROP INDEX IF EXISTS public.ix_driver_alarm_codes_driver_id;
DROP INDEX IF EXISTS public.idx_work_orders_status_type;
DROP INDEX IF EXISTS public.idx_talkie_reports_device_time;
DROP INDEX IF EXISTS public.idx_service_accounts_prefix;
DROP INDEX IF EXISTS public.idx_recordings_device_start;
DROP INDEX IF EXISTS public.idx_notifications_user_unread;
DROP INDEX IF EXISTS public.idx_drivers_name_version_active;
DROP INDEX IF EXISTS public.idx_alarms_system_created;
DROP INDEX IF EXISTS public.idx_alarms_status_created;
DROP INDEX IF EXISTS public.idx_alarms_device_created;
ALTER TABLE IF EXISTS ONLY public.work_units DROP CONSTRAINT IF EXISTS work_units_pkey;
ALTER TABLE IF EXISTS ONLY public.work_orders DROP CONSTRAINT IF EXISTS work_orders_pkey;
ALTER TABLE IF EXISTS ONLY public.work_order_maintenance_items DROP CONSTRAINT IF EXISTS work_order_maintenance_items_pkey;
ALTER TABLE IF EXISTS ONLY public.work_order_history DROP CONSTRAINT IF EXISTS work_order_history_pkey;
ALTER TABLE IF EXISTS ONLY public.work_order_alarm_items DROP CONSTRAINT IF EXISTS work_order_alarm_items_pkey;
ALTER TABLE IF EXISTS ONLY public.users DROP CONSTRAINT IF EXISTS users_pkey;
ALTER TABLE IF EXISTS ONLY public.user_login_logs DROP CONSTRAINT IF EXISTS user_login_logs_pkey;
ALTER TABLE IF EXISTS ONLY public.driver_targets DROP CONSTRAINT IF EXISTS uq_edge_driver_target;
ALTER TABLE IF EXISTS ONLY public.driver_params DROP CONSTRAINT IF EXISTS uq_driver_param;
ALTER TABLE IF EXISTS ONLY public.driver_alarm_codes DROP CONSTRAINT IF EXISTS uq_driver_alarm_code;
ALTER TABLE IF EXISTS ONLY public.alarm_rules DROP CONSTRAINT IF EXISTS uq_alarm_rules_type_code;
ALTER TABLE IF EXISTS ONLY public.talkie_reports DROP CONSTRAINT IF EXISTS talkie_reports_pkey;
ALTER TABLE IF EXISTS ONLY public.systems DROP CONSTRAINT IF EXISTS systems_pkey;
ALTER TABLE IF EXISTS ONLY public.service_accounts DROP CONSTRAINT IF EXISTS service_accounts_pkey;
ALTER TABLE IF EXISTS ONLY public.recordings DROP CONSTRAINT IF EXISTS recordings_pkey;
ALTER TABLE IF EXISTS ONLY public.projects DROP CONSTRAINT IF EXISTS projects_pkey;
ALTER TABLE IF EXISTS ONLY public.project_maintenance_users DROP CONSTRAINT IF EXISTS project_maintenance_users_pkey;
ALTER TABLE IF EXISTS ONLY public.project_engineering_users DROP CONSTRAINT IF EXISTS project_engineering_users_pkey;
ALTER TABLE IF EXISTS ONLY public.project_contact_users DROP CONSTRAINT IF EXISTS project_contact_users_pkey;
ALTER TABLE IF EXISTS ONLY public.product_types DROP CONSTRAINT IF EXISTS product_types_pkey;
ALTER TABLE IF EXISTS ONLY public.personnel DROP CONSTRAINT IF EXISTS personnel_pkey;
ALTER TABLE IF EXISTS ONLY public.patrol_tasks DROP CONSTRAINT IF EXISTS patrol_tasks_pkey;
ALTER TABLE IF EXISTS ONLY public.patrol_routes DROP CONSTRAINT IF EXISTS patrol_routes_pkey;
ALTER TABLE IF EXISTS ONLY public.patrol_route_points DROP CONSTRAINT IF EXISTS patrol_route_points_pkey;
ALTER TABLE IF EXISTS ONLY public.patrol_plans DROP CONSTRAINT IF EXISTS patrol_plans_pkey;
ALTER TABLE IF EXISTS ONLY public.patrol_exceptions DROP CONSTRAINT IF EXISTS patrol_exceptions_pkey;
ALTER TABLE IF EXISTS ONLY public.patrol_checkpoints DROP CONSTRAINT IF EXISTS patrol_checkpoints_pkey;
ALTER TABLE IF EXISTS ONLY public.patrol_checkins DROP CONSTRAINT IF EXISTS patrol_checkins_pkey;
ALTER TABLE IF EXISTS ONLY public.operation_logs DROP CONSTRAINT IF EXISTS operation_logs_pkey;
ALTER TABLE IF EXISTS ONLY public.notifications DROP CONSTRAINT IF EXISTS notifications_pkey;
ALTER TABLE IF EXISTS ONLY public.floors DROP CONSTRAINT IF EXISTS floors_pkey;
ALTER TABLE IF EXISTS ONLY public.drivers DROP CONSTRAINT IF EXISTS drivers_pkey;
ALTER TABLE IF EXISTS ONLY public.driver_targets DROP CONSTRAINT IF EXISTS driver_targets_pkey;
ALTER TABLE IF EXISTS ONLY public.driver_params DROP CONSTRAINT IF EXISTS driver_params_pkey;
ALTER TABLE IF EXISTS ONLY public.driver_alarm_codes DROP CONSTRAINT IF EXISTS driver_alarm_codes_pkey;
ALTER TABLE IF EXISTS ONLY public.devices DROP CONSTRAINT IF EXISTS devices_pkey;
ALTER TABLE IF EXISTS ONLY public.device_bindings DROP CONSTRAINT IF EXISTS device_bindings_pkey;
ALTER TABLE IF EXISTS ONLY public.departments DROP CONSTRAINT IF EXISTS departments_pkey;
ALTER TABLE IF EXISTS ONLY public.areas DROP CONSTRAINT IF EXISTS areas_pkey;
ALTER TABLE IF EXISTS ONLY public.alarms DROP CONSTRAINT IF EXISTS alarms_pkey;
ALTER TABLE IF EXISTS ONLY public.alarm_rules DROP CONSTRAINT IF EXISTS alarm_rules_pkey;
ALTER TABLE IF EXISTS ONLY public.alarm_codes DROP CONSTRAINT IF EXISTS alarm_codes_pkey;
ALTER TABLE IF EXISTS ONLY public.alarm_codes DROP CONSTRAINT IF EXISTS alarm_codes_code_key;
ALTER TABLE IF EXISTS public.work_units ALTER COLUMN id DROP DEFAULT;
ALTER TABLE IF EXISTS public.work_orders ALTER COLUMN id DROP DEFAULT;
ALTER TABLE IF EXISTS public.work_order_maintenance_items ALTER COLUMN id DROP DEFAULT;
ALTER TABLE IF EXISTS public.work_order_history ALTER COLUMN id DROP DEFAULT;
ALTER TABLE IF EXISTS public.work_order_alarm_items ALTER COLUMN id DROP DEFAULT;
ALTER TABLE IF EXISTS public.users ALTER COLUMN id DROP DEFAULT;
ALTER TABLE IF EXISTS public.user_login_logs ALTER COLUMN id DROP DEFAULT;
ALTER TABLE IF EXISTS public.talkie_reports ALTER COLUMN id DROP DEFAULT;
ALTER TABLE IF EXISTS public.systems ALTER COLUMN id DROP DEFAULT;
ALTER TABLE IF EXISTS public.service_accounts ALTER COLUMN id DROP DEFAULT;
ALTER TABLE IF EXISTS public.recordings ALTER COLUMN id DROP DEFAULT;
ALTER TABLE IF EXISTS public.projects ALTER COLUMN id DROP DEFAULT;
ALTER TABLE IF EXISTS public.product_types ALTER COLUMN id DROP DEFAULT;
ALTER TABLE IF EXISTS public.personnel ALTER COLUMN id DROP DEFAULT;
ALTER TABLE IF EXISTS public.patrol_tasks ALTER COLUMN id DROP DEFAULT;
ALTER TABLE IF EXISTS public.patrol_routes ALTER COLUMN id DROP DEFAULT;
ALTER TABLE IF EXISTS public.patrol_route_points ALTER COLUMN id DROP DEFAULT;
ALTER TABLE IF EXISTS public.patrol_plans ALTER COLUMN id DROP DEFAULT;
ALTER TABLE IF EXISTS public.patrol_exceptions ALTER COLUMN id DROP DEFAULT;
ALTER TABLE IF EXISTS public.patrol_checkpoints ALTER COLUMN id DROP DEFAULT;
ALTER TABLE IF EXISTS public.patrol_checkins ALTER COLUMN id DROP DEFAULT;
ALTER TABLE IF EXISTS public.operation_logs ALTER COLUMN id DROP DEFAULT;
ALTER TABLE IF EXISTS public.notifications ALTER COLUMN id DROP DEFAULT;
ALTER TABLE IF EXISTS public.floors ALTER COLUMN id DROP DEFAULT;
ALTER TABLE IF EXISTS public.drivers ALTER COLUMN id DROP DEFAULT;
ALTER TABLE IF EXISTS public.driver_targets ALTER COLUMN id DROP DEFAULT;
ALTER TABLE IF EXISTS public.driver_params ALTER COLUMN id DROP DEFAULT;
ALTER TABLE IF EXISTS public.driver_alarm_codes ALTER COLUMN id DROP DEFAULT;
ALTER TABLE IF EXISTS public.devices ALTER COLUMN id DROP DEFAULT;
ALTER TABLE IF EXISTS public.device_bindings ALTER COLUMN id DROP DEFAULT;
ALTER TABLE IF EXISTS public.departments ALTER COLUMN id DROP DEFAULT;
ALTER TABLE IF EXISTS public.areas ALTER COLUMN id DROP DEFAULT;
ALTER TABLE IF EXISTS public.alarms ALTER COLUMN id DROP DEFAULT;
ALTER TABLE IF EXISTS public.alarm_rules ALTER COLUMN id DROP DEFAULT;
ALTER TABLE IF EXISTS public.alarm_codes ALTER COLUMN id DROP DEFAULT;
DROP SEQUENCE IF EXISTS public.work_units_id_seq;
DROP TABLE IF EXISTS public.work_units;
DROP SEQUENCE IF EXISTS public.work_orders_id_seq;
DROP TABLE IF EXISTS public.work_orders;
DROP SEQUENCE IF EXISTS public.work_order_maintenance_items_id_seq;
DROP TABLE IF EXISTS public.work_order_maintenance_items;
DROP SEQUENCE IF EXISTS public.work_order_history_id_seq;
DROP TABLE IF EXISTS public.work_order_history;
DROP SEQUENCE IF EXISTS public.work_order_alarm_items_id_seq;
DROP TABLE IF EXISTS public.work_order_alarm_items;
DROP SEQUENCE IF EXISTS public.users_id_seq;
DROP TABLE IF EXISTS public.users;
DROP SEQUENCE IF EXISTS public.user_login_logs_id_seq;
DROP TABLE IF EXISTS public.user_login_logs;
DROP SEQUENCE IF EXISTS public.talkie_reports_id_seq;
DROP TABLE IF EXISTS public.talkie_reports;
DROP SEQUENCE IF EXISTS public.systems_id_seq;
DROP TABLE IF EXISTS public.systems;
DROP SEQUENCE IF EXISTS public.service_accounts_id_seq;
DROP TABLE IF EXISTS public.service_accounts;
DROP SEQUENCE IF EXISTS public.recordings_id_seq;
DROP TABLE IF EXISTS public.recordings;
DROP SEQUENCE IF EXISTS public.projects_id_seq;
DROP TABLE IF EXISTS public.projects;
DROP TABLE IF EXISTS public.project_maintenance_users;
DROP TABLE IF EXISTS public.project_engineering_users;
DROP TABLE IF EXISTS public.project_contact_users;
DROP SEQUENCE IF EXISTS public.product_types_id_seq;
DROP TABLE IF EXISTS public.product_types;
DROP SEQUENCE IF EXISTS public.personnel_id_seq;
DROP TABLE IF EXISTS public.personnel;
DROP SEQUENCE IF EXISTS public.patrol_tasks_id_seq;
DROP TABLE IF EXISTS public.patrol_tasks;
DROP SEQUENCE IF EXISTS public.patrol_routes_id_seq;
DROP TABLE IF EXISTS public.patrol_routes;
DROP SEQUENCE IF EXISTS public.patrol_route_points_id_seq;
DROP TABLE IF EXISTS public.patrol_route_points;
DROP SEQUENCE IF EXISTS public.patrol_plans_id_seq;
DROP TABLE IF EXISTS public.patrol_plans;
DROP SEQUENCE IF EXISTS public.patrol_exceptions_id_seq;
DROP TABLE IF EXISTS public.patrol_exceptions;
DROP SEQUENCE IF EXISTS public.patrol_checkpoints_id_seq;
DROP TABLE IF EXISTS public.patrol_checkpoints;
DROP SEQUENCE IF EXISTS public.patrol_checkins_id_seq;
DROP TABLE IF EXISTS public.patrol_checkins;
DROP SEQUENCE IF EXISTS public.operation_logs_id_seq;
DROP TABLE IF EXISTS public.operation_logs;
DROP SEQUENCE IF EXISTS public.notifications_id_seq;
DROP TABLE IF EXISTS public.notifications;
DROP SEQUENCE IF EXISTS public.floors_id_seq;
DROP TABLE IF EXISTS public.floors;
DROP SEQUENCE IF EXISTS public.drivers_id_seq;
DROP TABLE IF EXISTS public.drivers;
DROP SEQUENCE IF EXISTS public.driver_targets_id_seq;
DROP TABLE IF EXISTS public.driver_targets;
DROP SEQUENCE IF EXISTS public.driver_params_id_seq;
DROP TABLE IF EXISTS public.driver_params;
DROP SEQUENCE IF EXISTS public.driver_alarm_codes_id_seq;
DROP TABLE IF EXISTS public.driver_alarm_codes;
DROP SEQUENCE IF EXISTS public.devices_id_seq;
DROP TABLE IF EXISTS public.devices;
DROP SEQUENCE IF EXISTS public.device_bindings_id_seq;
DROP TABLE IF EXISTS public.device_bindings;
DROP SEQUENCE IF EXISTS public.departments_id_seq;
DROP TABLE IF EXISTS public.departments;
DROP SEQUENCE IF EXISTS public.areas_id_seq;
DROP TABLE IF EXISTS public.areas;
DROP SEQUENCE IF EXISTS public.alarms_id_seq;
DROP TABLE IF EXISTS public.alarms;
DROP SEQUENCE IF EXISTS public.alarm_rules_id_seq;
DROP TABLE IF EXISTS public.alarm_rules;
DROP SEQUENCE IF EXISTS public.alarm_codes_id_seq;
DROP TABLE IF EXISTS public.alarm_codes;
-- *not* dropping schema, since initdb creates it
--
-- Name: public; Type: SCHEMA; Schema: -; Owner: -
--

-- *not* creating schema, since initdb creates it


SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: alarm_codes; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.alarm_codes (
    id integer NOT NULL,
    code character varying(20) NOT NULL,
    name character varying(100) NOT NULL,
    level character varying(10) NOT NULL,
    icon character varying(100)
);


--
-- Name: alarm_codes_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.alarm_codes_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: alarm_codes_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.alarm_codes_id_seq OWNED BY public.alarm_codes.id;


--
-- Name: alarm_rules; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.alarm_rules (
    id integer NOT NULL,
    device_type character varying(50) NOT NULL,
    alarm_code character varying(20) NOT NULL,
    enabled boolean NOT NULL,
    threshold json,
    notify_roles json,
    created_at timestamp without time zone,
    updated_at timestamp without time zone
);


--
-- Name: alarm_rules_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.alarm_rules_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: alarm_rules_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.alarm_rules_id_seq OWNED BY public.alarm_rules.id;


--
-- Name: alarms; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.alarms (
    id integer NOT NULL,
    device_id integer,
    alarm_type character varying(20) NOT NULL,
    alarm_times integer NOT NULL,
    status character varying(10) NOT NULL,
    alarm_name character varying(100),
    system_id integer,
    location_desc character varying(200),
    area_id integer,
    floor_id integer,
    position_lng double precision,
    position_lat double precision,
    handled_by integer,
    handled_at timestamp without time zone,
    handle_note text,
    created_at timestamp without time zone,
    updated_at timestamp without time zone,
    project_id integer
);


--
-- Name: alarms_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.alarms_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: alarms_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.alarms_id_seq OWNED BY public.alarms.id;


--
-- Name: areas; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.areas (
    id integer NOT NULL,
    name character varying(100) NOT NULL,
    center_lng double precision NOT NULL,
    center_lat double precision NOT NULL,
    bounds_sw_lng double precision NOT NULL,
    bounds_sw_lat double precision NOT NULL,
    bounds_ne_lng double precision NOT NULL,
    bounds_ne_lat double precision NOT NULL,
    layer_transform json,
    boundary_polygon json,
    sort_order integer,
    created_at timestamp without time zone,
    updated_at timestamp without time zone,
    project_id integer
);


--
-- Name: areas_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.areas_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: areas_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.areas_id_seq OWNED BY public.areas.id;


--
-- Name: departments; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.departments (
    id integer NOT NULL,
    project_id integer NOT NULL,
    name character varying(255) NOT NULL,
    status integer,
    sort_order integer,
    tag character varying(255),
    created_at timestamp without time zone,
    updated_at timestamp without time zone,
    deleted_at timestamp without time zone
);


--
-- Name: departments_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.departments_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: departments_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.departments_id_seq OWNED BY public.departments.id;


--
-- Name: device_bindings; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.device_bindings (
    id integer NOT NULL,
    personnel_id integer NOT NULL,
    device_id integer NOT NULL,
    bound_at timestamp without time zone,
    unbound_at timestamp without time zone
);


--
-- Name: device_bindings_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.device_bindings_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: device_bindings_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.device_bindings_id_seq OWNED BY public.device_bindings.id;


--
-- Name: devices; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.devices (
    id integer NOT NULL,
    name character varying(100) NOT NULL,
    device_type character varying(50) NOT NULL,
    status character varying(20),
    device_image character varying(50),
    location character varying(200),
    position_lng double precision,
    position_lat double precision,
    area_id integer,
    floor_id integer,
    indoor_pos_x double precision,
    indoor_pos_y double precision,
    device_type_id integer,
    created_at timestamp without time zone,
    updated_at timestamp without time zone,
    deleted_at timestamp without time zone,
    parent_id integer,
    sn character varying(255),
    device_code character varying(255),
    device_ip character varying(255),
    device_port integer,
    device_channel_id character varying(255),
    address character varying(255),
    location_index character varying(255),
    location_image character varying(255),
    is_online boolean DEFAULT false,
    active_time bigint,
    remark character varying(255),
    tag character varying(255),
    sort_order integer DEFAULT 50,
    project_id integer,
    system_id integer,
    zone_id integer,
    alarm_type_config json,
    cabinet_no character varying(128),
    cabinet_sub_no character varying(128),
    cradle_charger_type integer
);


--
-- Name: devices_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.devices_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: devices_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.devices_id_seq OWNED BY public.devices.id;


--
-- Name: driver_alarm_codes; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.driver_alarm_codes (
    id integer NOT NULL,
    driver_id integer NOT NULL,
    code character varying(64) NOT NULL,
    name character varying(128) NOT NULL,
    level character varying(16),
    description text
);


--
-- Name: driver_alarm_codes_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.driver_alarm_codes_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: driver_alarm_codes_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.driver_alarm_codes_id_seq OWNED BY public.driver_alarm_codes.id;


--
-- Name: driver_params; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.driver_params (
    id integer NOT NULL,
    driver_id integer NOT NULL,
    param_code character varying(64) NOT NULL,
    param_name character varying(128),
    val_type character varying(32),
    val_scope character varying(255),
    def_value character varying(255),
    unit character varying(32),
    power_rw character varying(8),
    param_type character varying(32)
);


--
-- Name: driver_params_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.driver_params_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: driver_params_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.driver_params_id_seq OWNED BY public.driver_params.id;


--
-- Name: driver_targets; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.driver_targets (
    id integer NOT NULL,
    edge_sa_id integer NOT NULL,
    driver_name character varying(64) NOT NULL,
    desired_driver_id integer NOT NULL,
    assigned_by integer,
    assigned_at timestamp without time zone,
    applied_driver_id integer,
    applied_at timestamp without time zone,
    status character varying(16) NOT NULL,
    last_error text,
    applied_spring_port integer,
    port_conflict_with character varying(255)
);


--
-- Name: driver_targets_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.driver_targets_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: driver_targets_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.driver_targets_id_seq OWNED BY public.driver_targets.id;


--
-- Name: drivers; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.drivers (
    id integer NOT NULL,
    name character varying(64) NOT NULL,
    version character varying(32) NOT NULL,
    description text,
    file_path character varying(500) NOT NULL,
    file_size integer NOT NULL,
    sha256 character varying(64) NOT NULL,
    spring_port integer,
    application_name character varying(128),
    device_models json,
    uploaded_by integer,
    uploaded_at timestamp without time zone,
    deleted_at timestamp without time zone
);


--
-- Name: drivers_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.drivers_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: drivers_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.drivers_id_seq OWNED BY public.drivers.id;


--
-- Name: floors; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.floors (
    id integer NOT NULL,
    area_id integer NOT NULL,
    name character varying(50) NOT NULL,
    sort_order integer,
    scale double precision,
    ruler_data json,
    image_path character varying(500),
    image_width integer,
    image_height integer,
    created_at timestamp without time zone,
    updated_at timestamp without time zone,
    project_id integer
);


--
-- Name: floors_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.floors_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: floors_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.floors_id_seq OWNED BY public.floors.id;


--
-- Name: notifications; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.notifications (
    id integer NOT NULL,
    user_id integer NOT NULL,
    type character varying(50) NOT NULL,
    title character varying(200) NOT NULL,
    message text,
    ref_type character varying(50),
    ref_id integer,
    read_at timestamp without time zone,
    created_at timestamp without time zone
);


--
-- Name: notifications_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.notifications_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: notifications_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.notifications_id_seq OWNED BY public.notifications.id;


--
-- Name: operation_logs; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.operation_logs (
    id integer NOT NULL,
    user_id integer,
    type character varying(50),
    content character varying(500),
    ip character varying(45),
    created_at timestamp without time zone
);


--
-- Name: operation_logs_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.operation_logs_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: operation_logs_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.operation_logs_id_seq OWNED BY public.operation_logs.id;


--
-- Name: patrol_checkins; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.patrol_checkins (
    id integer NOT NULL,
    task_id integer,
    checkpoint_id integer,
    personnel_id integer,
    device_id integer,
    checkin_at timestamp without time zone,
    position_lng double precision,
    position_lat double precision,
    source character varying(20),
    event_type character varying(20) DEFAULT 'checkpoint'::character varying NOT NULL,
    is_success boolean DEFAULT true NOT NULL,
    exception_id integer
);


--
-- Name: patrol_checkins_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.patrol_checkins_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: patrol_checkins_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.patrol_checkins_id_seq OWNED BY public.patrol_checkins.id;


--
-- Name: patrol_checkpoints; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.patrol_checkpoints (
    id integer NOT NULL,
    name character varying(100) NOT NULL,
    type character varying(20) NOT NULL,
    position_lng double precision,
    position_lat double precision,
    area_id integer,
    floor_id integer,
    indoor_pos_x double precision,
    indoor_pos_y double precision,
    created_at timestamp without time zone,
    deleted_at timestamp without time zone,
    project_id integer
);


--
-- Name: patrol_checkpoints_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.patrol_checkpoints_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: patrol_checkpoints_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.patrol_checkpoints_id_seq OWNED BY public.patrol_checkpoints.id;


--
-- Name: patrol_exceptions; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.patrol_exceptions (
    id integer NOT NULL,
    task_id integer,
    reporter_id integer,
    exception_type character varying(40) NOT NULL,
    location_desc character varying(200),
    photos json,
    remark text,
    status character varying(20) NOT NULL,
    area_id integer,
    floor_id integer,
    position_lng double precision,
    position_lat double precision,
    resolved_by integer,
    resolved_at timestamp without time zone,
    resolution_note text,
    created_at timestamp without time zone,
    updated_at timestamp without time zone,
    deleted_at timestamp without time zone
);


--
-- Name: patrol_exceptions_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.patrol_exceptions_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: patrol_exceptions_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.patrol_exceptions_id_seq OWNED BY public.patrol_exceptions.id;


--
-- Name: patrol_plans; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.patrol_plans (
    id integer NOT NULL,
    name character varying(100) NOT NULL,
    route_id integer NOT NULL,
    start_date date NOT NULL,
    end_date date NOT NULL,
    time_start character varying(5) NOT NULL,
    time_end character varying(5) NOT NULL,
    schedule character varying(20) NOT NULL,
    week_days json,
    status character varying(20),
    created_at timestamp without time zone,
    deleted_at timestamp without time zone,
    serial_number character varying(32),
    member_ids json,
    project_id integer
);


--
-- Name: patrol_plans_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.patrol_plans_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: patrol_plans_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.patrol_plans_id_seq OWNED BY public.patrol_plans.id;


--
-- Name: patrol_route_points; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.patrol_route_points (
    id integer NOT NULL,
    route_id integer NOT NULL,
    checkpoint_id integer NOT NULL,
    seq_order integer NOT NULL,
    waypoints json
);


--
-- Name: patrol_route_points_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.patrol_route_points_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: patrol_route_points_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.patrol_route_points_id_seq OWNED BY public.patrol_route_points.id;


--
-- Name: patrol_routes; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.patrol_routes (
    id integer NOT NULL,
    name character varying(100) NOT NULL,
    mode character varying(20) NOT NULL,
    created_at timestamp without time zone,
    deleted_at timestamp without time zone,
    project_id integer
);


--
-- Name: patrol_routes_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.patrol_routes_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: patrol_routes_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.patrol_routes_id_seq OWNED BY public.patrol_routes.id;


--
-- Name: patrol_tasks; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.patrol_tasks (
    id integer NOT NULL,
    plan_id integer,
    name character varying(200) NOT NULL,
    route_id integer NOT NULL,
    task_date date NOT NULL,
    time_start character varying(5) NOT NULL,
    time_end character varying(5) NOT NULL,
    status character varying(20),
    created_at timestamp without time zone,
    serial_number character varying(32),
    member_ids json,
    completion_pct numeric(5,2),
    execution_time integer,
    started_at timestamp without time zone,
    finished_at timestamp without time zone,
    is_notified boolean DEFAULT false NOT NULL,
    project_id integer
);


--
-- Name: patrol_tasks_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.patrol_tasks_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: patrol_tasks_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.patrol_tasks_id_seq OWNED BY public.patrol_tasks.id;


--
-- Name: personnel; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.personnel (
    id integer NOT NULL,
    name character varying(50) NOT NULL,
    department character varying(100),
    location_desc character varying(200),
    position_lng double precision,
    position_lat double precision,
    area_id integer,
    floor_id integer,
    indoor_pos_x double precision,
    indoor_pos_y double precision,
    phone character varying(20),
    gender character varying(10),
    age integer,
    employee_id character varying(50),
    bound_device_id integer,
    is_online boolean,
    created_at timestamp without time zone,
    updated_at timestamp without time zone,
    deleted_at timestamp without time zone,
    nickname character varying(50),
    avatar character varying(255),
    email character varying(100),
    birthday date,
    role character varying(20) DEFAULT 'engineer'::character varying,
    status character varying(20) DEFAULT 'active'::character varying,
    remark text,
    last_active_at timestamp without time zone,
    project_id integer
);


--
-- Name: personnel_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.personnel_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: personnel_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.personnel_id_seq OWNED BY public.personnel.id;


--
-- Name: product_types; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.product_types (
    id integer NOT NULL,
    product_type character varying(50) NOT NULL,
    name character varying(100) NOT NULL,
    model character varying(100),
    brand character varying(100),
    mn character varying(100),
    spec text,
    description text,
    created_at timestamp without time zone,
    updated_at timestamp without time zone
);


--
-- Name: product_types_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.product_types_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: product_types_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.product_types_id_seq OWNED BY public.product_types.id;


--
-- Name: project_contact_users; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.project_contact_users (
    project_id integer NOT NULL,
    user_id integer NOT NULL
);


--
-- Name: project_engineering_users; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.project_engineering_users (
    project_id integer NOT NULL,
    user_id integer NOT NULL
);


--
-- Name: project_maintenance_users; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.project_maintenance_users (
    project_id integer NOT NULL,
    user_id integer NOT NULL
);


--
-- Name: projects; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.projects (
    id integer NOT NULL,
    name character varying(255) NOT NULL,
    type integer,
    code character varying(255),
    province character varying(20),
    city character varying(20),
    county character varying(20),
    address character varying(255),
    location json,
    channel_machine_num integer,
    terminal_num integer,
    intercom_num integer,
    engineering_unit_id integer,
    operating_unit_id integer,
    sort_order integer,
    tag character varying(255),
    status integer,
    beacon_threshold_min integer,
    beacon_threshold_max integer,
    effective_time integer,
    created_at timestamp without time zone,
    updated_at timestamp without time zone,
    deleted_at timestamp without time zone
);


--
-- Name: projects_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.projects_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: projects_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.projects_id_seq OWNED BY public.projects.id;


--
-- Name: recordings; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.recordings (
    id integer NOT NULL,
    device_id integer,
    personnel_id integer,
    call_type integer NOT NULL,
    duration integer,
    start_time timestamp without time zone,
    over_time timestamp without time zone,
    file_name character varying(500) NOT NULL,
    file_size integer,
    tag character varying(100),
    status integer NOT NULL,
    created_at timestamp without time zone,
    updated_at timestamp without time zone,
    project_id integer
);


--
-- Name: recordings_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.recordings_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: recordings_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.recordings_id_seq OWNED BY public.recordings.id;


--
-- Name: service_accounts; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.service_accounts (
    id integer NOT NULL,
    name character varying(64) NOT NULL,
    role character varying(32) NOT NULL,
    api_key_hash character varying(255) NOT NULL,
    api_key_prefix character varying(16) NOT NULL,
    project_id integer,
    hw_fingerprint character varying(64),
    fingerprint_locked_at timestamp without time zone,
    enabled boolean NOT NULL,
    last_used_at timestamp without time zone,
    last_used_ip character varying(64),
    created_at timestamp without time zone,
    updated_at timestamp without time zone,
    deleted_at timestamp without time zone
);


--
-- Name: service_accounts_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.service_accounts_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: service_accounts_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.service_accounts_id_seq OWNED BY public.service_accounts.id;


--
-- Name: systems; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.systems (
    id integer NOT NULL,
    project_id integer NOT NULL,
    name character varying(255) NOT NULL,
    code character varying(255),
    is_fire_system boolean,
    spectrum_type integer,
    spectrum character varying(255),
    sort_order integer,
    tag character varying(255),
    status integer,
    is_online boolean,
    created_at timestamp without time zone,
    updated_at timestamp without time zone,
    deleted_at timestamp without time zone
);


--
-- Name: systems_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.systems_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: systems_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.systems_id_seq OWNED BY public.systems.id;


--
-- Name: talkie_reports; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.talkie_reports (
    id integer NOT NULL,
    device_id integer,
    device_code character varying(64),
    project_id integer,
    battery integer,
    lng double precision,
    lat double precision,
    reported_at timestamp without time zone,
    raw json,
    created_at timestamp without time zone
);


--
-- Name: talkie_reports_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.talkie_reports_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: talkie_reports_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.talkie_reports_id_seq OWNED BY public.talkie_reports.id;


--
-- Name: user_login_logs; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.user_login_logs (
    id integer NOT NULL,
    user_id integer,
    ip character varying(45),
    platform character varying(30),
    client character varying(200),
    type character varying(20),
    created_at timestamp without time zone
);


--
-- Name: user_login_logs_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.user_login_logs_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: user_login_logs_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.user_login_logs_id_seq OWNED BY public.user_login_logs.id;


--
-- Name: users; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.users (
    id integer NOT NULL,
    account character varying(100) NOT NULL,
    password_hash character varying(256) NOT NULL,
    realname character varying(100),
    phone character varying(20),
    role character varying(20) NOT NULL,
    status integer,
    last_login_at timestamp without time zone,
    created_at timestamp without time zone,
    updated_at timestamp without time zone,
    deleted_at timestamp without time zone,
    nickname character varying(100) DEFAULT ''::character varying,
    email character varying(100),
    avatar character varying(255) DEFAULT ''::character varying,
    gender character varying(10) DEFAULT ''::character varying,
    summary character varying(255) DEFAULT ''::character varying,
    province character varying(20) DEFAULT ''::character varying,
    city character varying(20) DEFAULT ''::character varying,
    county character varying(20) DEFAULT ''::character varying,
    push_enabled boolean DEFAULT false,
    type character varying(20) DEFAULT 'user'::character varying,
    work_unit_type integer DEFAULT 0,
    work_unit_id integer,
    is_vip boolean DEFAULT false,
    vip_mode character varying(50) DEFAULT ''::character varying,
    is_vip_auto_renew boolean DEFAULT false,
    vip_auto_renew_mode integer DEFAULT 0,
    vip_overtime timestamp without time zone
);


--
-- Name: users_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.users_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: users_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.users_id_seq OWNED BY public.users.id;


--
-- Name: work_order_alarm_items; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.work_order_alarm_items (
    id integer NOT NULL,
    order_id integer NOT NULL,
    alarm_id integer,
    device_id integer,
    alarm_info character varying(200),
    status integer NOT NULL,
    remark text,
    created_at timestamp without time zone
);


--
-- Name: work_order_alarm_items_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.work_order_alarm_items_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: work_order_alarm_items_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.work_order_alarm_items_id_seq OWNED BY public.work_order_alarm_items.id;


--
-- Name: work_order_history; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.work_order_history (
    id integer NOT NULL,
    order_id integer NOT NULL,
    title character varying(500) NOT NULL,
    created_by character varying(100),
    created_at timestamp without time zone
);


--
-- Name: work_order_history_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.work_order_history_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: work_order_history_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.work_order_history_id_seq OWNED BY public.work_order_history.id;


--
-- Name: work_order_maintenance_items; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.work_order_maintenance_items (
    id integer NOT NULL,
    order_id integer NOT NULL,
    maintenance_type integer NOT NULL,
    title character varying(100) NOT NULL,
    status integer NOT NULL,
    remark text,
    created_at timestamp without time zone
);


--
-- Name: work_order_maintenance_items_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.work_order_maintenance_items_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: work_order_maintenance_items_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.work_order_maintenance_items_id_seq OWNED BY public.work_order_maintenance_items.id;


--
-- Name: work_orders; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.work_orders (
    id integer NOT NULL,
    order_no character varying(20) NOT NULL,
    type integer NOT NULL,
    name character varying(200) NOT NULL,
    description text,
    status integer NOT NULL,
    audit_remarks text,
    personnel_ids json,
    created_by character varying(100),
    started_at timestamp without time zone,
    finished_at timestamp without time zone,
    created_at timestamp without time zone,
    updated_at timestamp without time zone,
    deleted_at timestamp without time zone,
    project_id integer
);


--
-- Name: work_orders_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.work_orders_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: work_orders_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.work_orders_id_seq OWNED BY public.work_orders.id;


--
-- Name: work_units; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.work_units (
    id integer NOT NULL,
    parent_id integer,
    type integer NOT NULL,
    level integer,
    name character varying(255) NOT NULL,
    province character varying(20),
    city character varying(20),
    county character varying(20),
    address character varying(255),
    leader character varying(100),
    contact character varying(20),
    sort_order integer,
    tag character varying(255),
    status integer,
    created_at timestamp without time zone,
    updated_at timestamp without time zone,
    deleted_at timestamp without time zone
);


--
-- Name: work_units_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.work_units_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: work_units_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.work_units_id_seq OWNED BY public.work_units.id;


--
-- Name: alarm_codes id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.alarm_codes ALTER COLUMN id SET DEFAULT nextval('public.alarm_codes_id_seq'::regclass);


--
-- Name: alarm_rules id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.alarm_rules ALTER COLUMN id SET DEFAULT nextval('public.alarm_rules_id_seq'::regclass);


--
-- Name: alarms id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.alarms ALTER COLUMN id SET DEFAULT nextval('public.alarms_id_seq'::regclass);


--
-- Name: areas id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.areas ALTER COLUMN id SET DEFAULT nextval('public.areas_id_seq'::regclass);


--
-- Name: departments id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.departments ALTER COLUMN id SET DEFAULT nextval('public.departments_id_seq'::regclass);


--
-- Name: device_bindings id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.device_bindings ALTER COLUMN id SET DEFAULT nextval('public.device_bindings_id_seq'::regclass);


--
-- Name: devices id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.devices ALTER COLUMN id SET DEFAULT nextval('public.devices_id_seq'::regclass);


--
-- Name: driver_alarm_codes id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.driver_alarm_codes ALTER COLUMN id SET DEFAULT nextval('public.driver_alarm_codes_id_seq'::regclass);


--
-- Name: driver_params id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.driver_params ALTER COLUMN id SET DEFAULT nextval('public.driver_params_id_seq'::regclass);


--
-- Name: driver_targets id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.driver_targets ALTER COLUMN id SET DEFAULT nextval('public.driver_targets_id_seq'::regclass);


--
-- Name: drivers id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.drivers ALTER COLUMN id SET DEFAULT nextval('public.drivers_id_seq'::regclass);


--
-- Name: floors id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.floors ALTER COLUMN id SET DEFAULT nextval('public.floors_id_seq'::regclass);


--
-- Name: notifications id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.notifications ALTER COLUMN id SET DEFAULT nextval('public.notifications_id_seq'::regclass);


--
-- Name: operation_logs id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.operation_logs ALTER COLUMN id SET DEFAULT nextval('public.operation_logs_id_seq'::regclass);


--
-- Name: patrol_checkins id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.patrol_checkins ALTER COLUMN id SET DEFAULT nextval('public.patrol_checkins_id_seq'::regclass);


--
-- Name: patrol_checkpoints id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.patrol_checkpoints ALTER COLUMN id SET DEFAULT nextval('public.patrol_checkpoints_id_seq'::regclass);


--
-- Name: patrol_exceptions id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.patrol_exceptions ALTER COLUMN id SET DEFAULT nextval('public.patrol_exceptions_id_seq'::regclass);


--
-- Name: patrol_plans id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.patrol_plans ALTER COLUMN id SET DEFAULT nextval('public.patrol_plans_id_seq'::regclass);


--
-- Name: patrol_route_points id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.patrol_route_points ALTER COLUMN id SET DEFAULT nextval('public.patrol_route_points_id_seq'::regclass);


--
-- Name: patrol_routes id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.patrol_routes ALTER COLUMN id SET DEFAULT nextval('public.patrol_routes_id_seq'::regclass);


--
-- Name: patrol_tasks id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.patrol_tasks ALTER COLUMN id SET DEFAULT nextval('public.patrol_tasks_id_seq'::regclass);


--
-- Name: personnel id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.personnel ALTER COLUMN id SET DEFAULT nextval('public.personnel_id_seq'::regclass);


--
-- Name: product_types id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.product_types ALTER COLUMN id SET DEFAULT nextval('public.product_types_id_seq'::regclass);


--
-- Name: projects id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.projects ALTER COLUMN id SET DEFAULT nextval('public.projects_id_seq'::regclass);


--
-- Name: recordings id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.recordings ALTER COLUMN id SET DEFAULT nextval('public.recordings_id_seq'::regclass);


--
-- Name: service_accounts id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.service_accounts ALTER COLUMN id SET DEFAULT nextval('public.service_accounts_id_seq'::regclass);


--
-- Name: systems id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.systems ALTER COLUMN id SET DEFAULT nextval('public.systems_id_seq'::regclass);


--
-- Name: talkie_reports id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.talkie_reports ALTER COLUMN id SET DEFAULT nextval('public.talkie_reports_id_seq'::regclass);


--
-- Name: user_login_logs id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.user_login_logs ALTER COLUMN id SET DEFAULT nextval('public.user_login_logs_id_seq'::regclass);


--
-- Name: users id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.users ALTER COLUMN id SET DEFAULT nextval('public.users_id_seq'::regclass);


--
-- Name: work_order_alarm_items id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.work_order_alarm_items ALTER COLUMN id SET DEFAULT nextval('public.work_order_alarm_items_id_seq'::regclass);


--
-- Name: work_order_history id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.work_order_history ALTER COLUMN id SET DEFAULT nextval('public.work_order_history_id_seq'::regclass);


--
-- Name: work_order_maintenance_items id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.work_order_maintenance_items ALTER COLUMN id SET DEFAULT nextval('public.work_order_maintenance_items_id_seq'::regclass);


--
-- Name: work_orders id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.work_orders ALTER COLUMN id SET DEFAULT nextval('public.work_orders_id_seq'::regclass);


--
-- Name: work_units id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.work_units ALTER COLUMN id SET DEFAULT nextval('public.work_units_id_seq'::regclass);


--
-- Data for Name: alarm_codes; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.alarm_codes (id, code, name, level, icon) FROM stdin;
2	2	掉电告警	critical	\N
3	3	功放电压上限告警	high	\N
4	4	功放电压下限告警	high	\N
5	5	驻波告警	high	\N
6	6	过温告警	high	\N
7	7	发射功率下线告警	medium	\N
8	8	联网告警	critical	\N
9	10	下行输入过功率告警	high	\N
10	11	上行输出过功率告警	high	\N
11	12	收无光告警	high	\N
12	14	收无光告警	high	\N
13	16	发无光告警	high	\N
14	18	发无光告警	high	\N
15	20	模组故障	critical	\N
16	21	离线告警	critical	\N
17	22	光口0断开	high	\N
18	23	光口1断开	high	\N
19	24	光口2断开	high	\N
20	25	光口3断开	high	\N
21	29	下行输出过功率告警	high	\N
22	31	上行ALC告警	medium	\N
23	32	下行ALC告警	medium	\N
24	35	欠功率告警	high	\N
25	36	欠压告警	high	\N
26	37	电压低告警	medium	\N
27	38	温度过高告警	high	\N
28	39	温度过低告警	medium	\N
29	40	电压过高告警	high	\N
30	41	电压过低告警	medium	\N
1	1	风扇告警	medium	\N
\.


--
-- Data for Name: alarm_rules; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.alarm_rules (id, device_type, alarm_code, enabled, threshold, notify_roles, created_at, updated_at) FROM stdin;
3	channel_machine	1	t	null	null	2026-04-11 17:23:50.178762	2026-04-11 17:23:50.178772
4	channel_machine	2	t	null	null	2026-04-11 17:23:50.178773	2026-04-11 17:23:50.178773
5	proximal_machine	1	t	null	null	2026-04-11 17:23:50.178774	2026-04-11 17:23:50.178774
6	proximal_machine	2	t	null	null	2026-04-11 17:23:50.178774	2026-04-11 17:23:50.178775
7	proximal_machine	3	t	null	null	2026-04-11 17:23:50.178775	2026-04-11 17:23:50.178775
8	proximal_machine	4	t	null	null	2026-04-11 17:23:50.178776	2026-04-11 17:23:50.178776
9	proximal_machine	5	t	null	null	2026-04-11 17:23:50.178776	2026-04-11 17:23:50.178777
10	proximal_machine	6	t	null	null	2026-04-11 17:23:50.178777	2026-04-11 17:23:50.178777
11	proximal_machine	7	t	null	null	2026-04-11 17:23:50.178778	2026-04-11 17:23:50.178778
12	proximal_machine	8	t	null	null	2026-04-11 17:23:50.178779	2026-04-11 17:23:50.178779
13	proximal_machine	10	t	null	null	2026-04-11 17:23:50.178779	2026-04-11 17:23:50.17878
14	proximal_machine	11	t	null	null	2026-04-11 17:23:50.17878	2026-04-11 17:23:50.178781
15	proximal_machine	12	t	null	null	2026-04-11 17:23:50.178781	2026-04-11 17:23:50.178781
16	proximal_machine	14	t	null	null	2026-04-11 17:23:50.178782	2026-04-11 17:23:50.178782
17	proximal_machine	16	t	null	null	2026-04-11 17:23:50.178783	2026-04-11 17:23:50.178783
18	proximal_machine	18	t	null	null	2026-04-11 17:23:50.178783	2026-04-11 17:23:50.178783
19	proximal_machine	20	t	null	null	2026-04-11 17:23:50.178784	2026-04-11 17:23:50.178784
20	proximal_machine	21	t	null	null	2026-04-11 17:23:50.178784	2026-04-11 17:23:50.178785
21	proximal_machine	22	t	null	null	2026-04-11 17:23:50.178785	2026-04-11 17:23:50.178785
22	proximal_machine	23	t	null	null	2026-04-11 17:23:50.178786	2026-04-11 17:23:50.178786
23	proximal_machine	24	t	null	null	2026-04-11 17:23:50.178786	2026-04-11 17:23:50.178786
24	proximal_machine	25	t	null	null	2026-04-11 17:23:50.178787	2026-04-11 17:23:50.178787
25	proximal_machine	29	t	null	null	2026-04-11 17:23:50.178787	2026-04-11 17:23:50.178788
26	proximal_machine	31	t	null	null	2026-04-11 17:23:50.178788	2026-04-11 17:23:50.178788
27	proximal_machine	32	t	null	null	2026-04-11 17:23:50.178789	2026-04-11 17:23:50.178789
28	proximal_machine	35	t	null	null	2026-04-11 17:23:50.178789	2026-04-11 17:23:50.17879
29	proximal_machine	36	t	null	null	2026-04-11 17:23:50.17879	2026-04-11 17:23:50.17879
30	proximal_machine	37	t	null	null	2026-04-11 17:23:50.178791	2026-04-11 17:23:50.178791
31	proximal_machine	38	t	null	null	2026-04-11 17:23:50.178791	2026-04-11 17:23:50.178791
32	proximal_machine	39	t	null	null	2026-04-11 17:23:50.178792	2026-04-11 17:23:50.178792
33	proximal_machine	40	t	null	null	2026-04-11 17:23:50.178792	2026-04-11 17:23:50.178793
34	proximal_machine	41	t	null	null	2026-04-11 17:23:50.178793	2026-04-11 17:23:50.178793
\.


--
-- Data for Name: alarms; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.alarms (id, device_id, alarm_type, alarm_times, status, alarm_name, system_id, location_desc, area_id, floor_id, position_lng, position_lat, handled_by, handled_at, handle_note, created_at, updated_at, project_id) FROM stdin;
1	10826	1	1	pending	风扇告警	0	lab	\N	\N	\N	\N	\N	\N	\N	2026-04-14 08:47:37.538908	2026-04-14 08:47:37.538909	\N
2	10827	6	1	pending	过温告警	0	driver-smoke	\N	\N	\N	\N	\N	\N	\N	2026-04-14 08:52:36.576073	2026-04-14 08:52:36.576074	\N
3	10828	6	1	pending	过温告警	0	driver-smoke	\N	\N	\N	\N	\N	\N	\N	2026-04-14 09:13:20.649064	2026-04-14 09:13:20.649065	\N
4	10829	6	1	pending	过温告警	0	driver-smoke	\N	\N	\N	\N	\N	\N	\N	2026-04-14 11:13:20.752909	2026-04-14 11:13:20.75291	\N
5	10830	6	1	pending	过温告警	0	driver-smoke	\N	\N	\N	\N	\N	\N	\N	2026-04-14 11:13:44.504445	2026-04-14 11:13:44.504446	\N
6	10831	6	1	pending	过温告警	0	driver-smoke	\N	\N	\N	\N	\N	\N	\N	2026-04-14 11:19:16.633706	2026-04-14 11:19:16.633707	\N
7	10832	6	1	pending	过温告警	0	driver-smoke	\N	\N	\N	\N	\N	\N	\N	2026-04-14 12:36:06.4227	2026-04-14 12:36:06.422701	\N
8	10834	6	1	pending	过温告警	0	driver-smoke	\N	\N	\N	\N	\N	\N	\N	2026-04-14 15:30:07.629445	2026-04-14 15:30:07.629446	\N
\.


--
-- Data for Name: areas; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.areas (id, name, center_lng, center_lat, bounds_sw_lng, bounds_sw_lat, bounds_ne_lng, bounds_ne_lat, layer_transform, boundary_polygon, sort_order, created_at, updated_at, project_id) FROM stdin;
2	厂房	121.37771000000001	31.2788525	121.377524	31.278671	121.377896	31.279034	{"opacity": 100, "scale": 100, "x": 0, "y": 0, "rotate": 0}	[[121.377543, 31.278843], [121.377524, 31.278719], [121.377845, 31.278671], [121.377896, 31.27902], [121.377742, 31.279034], [121.377705, 31.278827]]	1	2026-03-15 11:37:07.302515	2026-03-15 11:44:45.802135	35
3	施总小窝	121.375941	31.278768	121.375767	31.278638	121.376115	31.278898	{"opacity": 100, "scale": 100, "x": 0, "y": 0, "rotate": 0}	[[121.375871, 31.278898], [121.375855, 31.278844], [121.375795, 31.278848], [121.375767, 31.278659], [121.375945, 31.278638], [121.375961, 31.278738], [121.376088, 31.278718], [121.376115, 31.278866]]	2	2026-03-15 11:37:07.302517	2026-03-15 11:45:44.955743	35
1	公司大楼	121.3775215	31.2783595	121.377018855	31.278089034999997	121.378024145	31.278629965000004	{"opacity": 100, "scale": 100, "x": 0, "y": 0, "rotate": 7}	[[121.377459, 31.278464], [121.377404, 31.278279], [121.37776, 31.278245], [121.377811, 31.278426]]	0	2026-03-15 11:37:07.302509	2026-03-15 17:17:24.21757	35
\.


--
-- Data for Name: departments; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.departments (id, project_id, name, status, sort_order, tag, created_at, updated_at, deleted_at) FROM stdin;
72	19	保安一部	1	3		2023-01-13 06:56:57	2023-01-13 06:56:57	\N
73	19	保安二部	1	50		2023-01-13 06:58:11	2023-01-13 06:58:11	\N
74	19	保安三部	1	2		2023-01-13 06:58:57	2023-01-13 06:58:57	\N
93	25	保安一部	1	1		\N	\N	\N
94	25	保安二部	1	2		\N	\N	\N
95	25	保安三部	1	3		\N	\N	\N
97	3	测试	1	50		2023-07-21 14:23:55	2023-07-21 14:23:55	\N
98	3	测试	1	50		2023-07-21 14:24:39	2023-07-21 14:24:39	\N
99	3	测试2	1	50		2023-07-21 14:31:31	2023-07-21 14:31:31	\N
100	3	测试3	1	50		2023-07-21 14:44:45	2023-07-21 14:44:45	\N
101	3	测试4	1	50		2023-07-21 14:45:12	2023-07-21 14:45:12	\N
102	1	保安一部	1	50		2023-08-03 10:01:21	2023-08-03 10:01:21	\N
103	1	测试一部	1	50		2023-08-03 14:41:28	2023-08-03 14:41:28	\N
104	1	测试二部	1	50		2023-08-03 14:42:20	2023-08-03 14:42:20	\N
105	1	测试三部	1	50		2023-08-03 14:42:52	2023-08-03 14:42:52	\N
106	25	1212	1	50		2023-08-18 11:03:01	2023-08-18 11:03:01	\N
111	35	保安部门	1	50		2023-11-22 15:02:29	2023-11-22 15:02:29	\N
113	35	保安	1	50		2023-12-15 14:50:34	2023-12-15 14:50:34	\N
114	35	保安6队	1	50		2024-05-07 14:52:43	2024-05-07 14:52:43	\N
116	35	666	1	50		2024-05-08 09:14:32	2024-05-08 09:14:32	\N
120	35	7777	1	50		\N	\N	\N
\.


--
-- Data for Name: device_bindings; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.device_bindings (id, personnel_id, device_id, bound_at, unbound_at) FROM stdin;
1	20	10805	\N	\N
2	64	10806	2023-10-17 12:03:20	\N
3	66	10798	2023-10-11 14:26:12	\N
4	98	10824	2024-11-12 15:58:01	\N
\.


--
-- Data for Name: devices; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.devices (id, name, device_type, status, device_image, location, position_lng, position_lat, area_id, floor_id, indoor_pos_x, indoor_pos_y, device_type_id, created_at, updated_at, deleted_at, parent_id, sn, device_code, device_ip, device_port, device_channel_id, address, location_index, location_image, is_online, active_time, remark, tag, sort_order, project_id, system_id, zone_id, alarm_type_config, cabinet_no, cabinet_sub_no, cradle_charger_type) FROM stdin;
4	定向耦合合路器 350MHz	合路器	online		消防控制室总机房 4#机柜	121.384636	31.245567	13	14	\N	\N	9	2022-04-07 07:39:20	2024-05-28 22:00:03	\N	\N	\N	\N		\N	4	消防控制室总机房 4#机柜	1	1665395853DIbS.jpg	f	1666773864	消防4合路		50	25	1	1	\N	\N	\N	\N
5	分路器 350-430MHz	分路器	online		消防控制室总机房 4#机柜	121.301633	31.189428	11	6	\N	\N	15	2022-04-07 07:39:20	2024-05-28 22:00:03	\N	\N	\N	\N		\N	5	消防控制室总机房 4#机柜	1		f	1666773873	消防4分路		50	1	1	1	\N	\N	\N	\N
6	双工器 350MHz	双工器	online		消防控制室总机房 4#机柜	121.301708	31.189355	1	7	\N	\N	19	2022-04-07 07:39:20	2024-05-28 22:00:03	\N	\N	\N	\N		\N	6	消防控制室总机房 4#机柜	1		f	\N	消防双工器		50	1	1	1	\N	\N	\N	\N
56	定向耦合合路器 400MHz	合路器	online		消防控制室总机房1#机柜	\N	\N	11	8	\N	\N	10	2022-04-07 11:08:17	2024-05-28 22:00:03	\N	\N	\N	\N		\N	56	消防控制室总机房1#机柜			f	\N	物业8合路		50	1	2	32	\N	\N	\N	\N
57	分路器 350-430MHz	分路器	online		消防控制室总机房1#机柜	\N	\N	\N	\N	\N	\N	17	2022-04-07 11:08:17	2024-05-28 22:00:03	\N	\N	\N	\N		\N	57	消防控制室总机房1#机柜			f	\N	物业8分路		50	1	2	32	\N	\N	\N	\N
58	双工器 400MHz	双工器	online		消防控制室总机房1#机柜	\N	\N	\N	\N	\N	\N	22	2022-04-07 11:08:17	2024-05-28 22:00:03	\N	\N	\N	\N		\N	58	消防控制室总机房1#机柜			f	\N	物业双工器		50	1	2	32	\N	\N	\N	\N
942	双工器 400MHz	双工器	online		隧道管理中心2F机房无线机柜	\N	\N	\N	\N	\N	\N	22	2022-04-07 11:25:20	2024-05-28 22:00:03	\N	\N	\N	\N		\N	1442	隧道管理中心2F机房无线机柜			f	\N	调度双工器		50	2	3	66	\N	\N	\N	\N
954	DMR数字常规信道机	信道机	online		隧道管理中心2F机房无线机柜	\N	\N	\N	\N	\N	\N	1	2022-04-07 11:32:52	2024-05-28 22:00:03	\N	\N	\N	\N	192.168.1.4	80	1469	隧道管理中心2F机房无线机柜			f	\N	消防指挥 模拟		50	2	4	66	\N	\N	\N	\N
955	消防战斗1#	信道机	online		隧道管理中心2F机房无线机柜	\N	\N	\N	\N	\N	\N	1	2022-04-07 11:32:52	2024-05-28 22:00:03	\N	\N	AZR10QBGANQ1AN8	\N	192.168.1.5	80	1470	隧道管理中心2F机房无线机柜			f	1667296059	消防战斗1 模拟		50	5	10	147	\N	\N	\N	\N
956	DMR数字常规信道机	信道机	online		隧道管理中心2F机房无线机柜	\N	\N	\N	\N	\N	\N	2	2022-04-07 11:32:52	2024-05-28 22:00:03	\N	\N	\N	\N	192.168.1.6	80	1471	隧道管理中心2F机房无线机柜			f	\N	消防战斗2 模拟		50	2	4	66	\N	\N	\N	\N
957	定向耦合合路器 350MHz	合路器	online		隧道管理中心2F机房无线机柜	\N	\N	\N	\N	\N	\N	9	2022-04-07 11:32:52	2024-05-28 22:00:03	\N	\N	\N	\N		\N	1472	隧道管理中心2F机房无线机柜			f	\N	消防4合路		50	2	4	66	\N	\N	\N	\N
958	分路器 350-430MHz	分路器	online		隧道管理中心2F机房无线机柜	\N	\N	\N	\N	\N	\N	15	2022-04-07 11:32:52	2024-05-28 22:00:03	\N	\N	\N	\N		\N	1473	隧道管理中心2F机房无线机柜			f	\N	消防4分路		50	2	4	66	\N	\N	\N	\N
959	双工器 350MHz	双工器	online		隧道管理中心2F机房无线机柜	\N	\N	\N	\N	\N	\N	22	2022-04-07 11:32:52	2024-05-28 22:00:03	\N	\N	\N	\N		\N	1474	隧道管理中心2F机房无线机柜			f	\N	消防双工器		50	2	4	66	\N	\N	\N	\N
965	DMR数字智能信道机 400MHz 25W	信道机	online		酒店消防控制中心B2F 4#机柜	\N	\N	\N	\N	\N	\N	2	2022-04-07 11:46:53	2024-05-28 22:00:03	\N	\N	\N	\N	192.168.2.2	80	1480	酒店消防控制中心B2F 4#机柜			f	\N	酒店主站001#		50	3	5	69	\N	\N	\N	\N
966	DMR数字智能信道机 400MHz 25W	信道机	online		酒店消防控制中心B2F 4#机柜	\N	\N	\N	\N	\N	\N	2	2022-04-07 11:46:53	2024-05-28 22:00:03	\N	\N	\N	\N	192.168.2.3	80	1481	酒店消防控制中心B2F 4#机柜			f	\N	酒店从站002#		50	3	5	69	\N	\N	\N	\N
967	DMR数字智能信道机 400MHz 25W	信道机	online		酒店消防控制中心B2F 4#机柜	\N	\N	\N	\N	\N	\N	2	2022-04-07 11:46:53	2024-05-28 22:00:03	\N	\N	\N	\N	192.168.2.4	80	1482	酒店消防控制中心B2F 4#机柜			f	\N	酒店从站003#		50	3	5	69	\N	\N	\N	\N
968	DMR数字智能信道机 400MHz 25W	信道机	online		酒店消防控制中心B2F 4#机柜	\N	\N	\N	\N	\N	\N	2	2022-04-07 11:46:53	2024-05-28 22:00:03	\N	\N	\N	\N	192.168.2.5	80	1483	酒店消防控制中心B2F 4#机柜			f	\N	酒店从站004#		50	3	5	69	\N	\N	\N	\N
969	定向耦合合路器 400MHz	分路器	online		酒店消防控制中心B2F 4#机柜	\N	\N	\N	\N	\N	\N	15	2022-04-07 11:46:53	2024-05-28 22:00:03	\N	\N	\N	\N		\N	1484	酒店消防控制中心B2F 4#机柜			f	\N	酒店4合路		50	3	5	69	\N	\N	\N	\N
970	分路器 350-430MHz	分路器	online		酒店消防控制中心B2F 4#机柜	\N	\N	\N	\N	\N	\N	15	2022-04-07 11:46:53	2024-05-28 22:00:03	\N	\N	\N	\N		\N	1485	酒店消防控制中心B2F 4#机柜			f	\N	酒店防4分路		50	3	5	69	\N	\N	\N	\N
971	双工器 400MHz	双工器	online		酒店消防控制中心B2F 4#机柜	\N	\N	\N	\N	\N	\N	22	2022-04-07 11:46:53	2024-05-28 22:00:03	\N	\N	\N	\N		\N	1486	酒店消防控制中心B2F 4#机柜			f	\N	酒店双工器		50	3	5	69	\N	\N	\N	\N
1031	ERC主站001#	信道机	online	0	ERC管理中心机房，无线通信机柜	\N	\N	\N	\N	\N	\N	1	2022-10-08 08:35:45	2024-05-28 22:00:03	\N	\N	AZR10QBGANQ1AN2	6ef571551d2e426b82aa4970e9c1977b	192.168.1.254	\N	237	ERC管理中心机房，无线通信机柜	0	0	f	1665218555	0	0	50	2	3	63	\N	\N	\N	\N
1032	ERC从站002#	信道机	online	0	ERC管理中心机房，无线通信机柜	\N	\N	\N	\N	\N	\N	1	2022-10-08 08:35:45	2024-05-28 22:00:03	\N	\N	AZR10QBGANQ1AN2	22cad1aad6a14278be1f368b6032a630	192.168.1.253	\N	238	ERC管理中心机房，无线通信机柜	0	0	f	1665218560	0	0	50	2	3	63	\N	\N	\N	\N
1033	ERC近端01#	近端机	online	0	ERC管理中心机房，无线通信机柜	\N	\N	\N	\N	\N	\N	63	2022-10-08 08:35:45	2024-05-28 22:00:03	\N	\N	SN202110521080010300	6aa95fa46ccd4991b9484710fa6b6ec0	192.168.1.255	\N	239	ERC管理中心机房，无线通信机柜	0	0	f	1665218559	0	0	50	2	3	63	\N	\N	\N	\N
1034	ERC远端01-1#	远端机	online	0	PMD8 3F 弱电机房308#	\N	\N	\N	\N	\N	\N	63	2022-10-08 08:35:45	2024-05-28 22:00:03	\N	1033	SN202110521080010301	f425ab4c5a9640d6b605e2b1e6a63bb7	192.168.2.2	\N	240	PMD8 3F 弱电机房308#	0	0	f	1665218561	0	0	50	2	3	64	\N	\N	\N	\N
1035	ERC远端01-2#	远端机	online	0	PMD8 3F 弱电机房308#	\N	\N	\N	\N	\N	\N	63	2022-10-08 08:35:45	2024-05-28 22:00:03	\N	1033	SN202110521080010302	45de846f8aae4681a10f681076e7919b	192.168.2.3	\N	241	PMD8 3F 弱电机房308#	0	0	f	1665218558	0	0	50	2	3	65	\N	\N	\N	\N
1036	ERC远端01-3#	远端机	online	0	SN（FAB）1F西侧弱电机房 102#	\N	\N	\N	\N	\N	\N	63	2022-10-08 08:35:45	2024-05-28 22:00:03	\N	1033	SN202110521080010303	0aff45058b784850ac1d3ca839c29a60	192.168.2.4	\N	242	SN（FAB）1F西侧弱电机房 102#	0	0	f	1665218558	0	0	50	2	3	76	\N	\N	\N	\N
1037	ERC远端01-4#	远端机	online	0	SN（FAB）1F中部弱电机房 114#	\N	\N	\N	\N	\N	\N	63	2022-10-08 08:35:45	2024-05-28 22:00:03	\N	1033	SN202110521080010304	e798d327f1884a1b9231d3aca9d7bfde	192.168.2.5	\N	243	SN（FAB）1F中部弱电机房 114#	0	0	f	1665218557	0	0	50	2	3	77	\N	\N	\N	\N
1038	ERC远端01-5#	远端机	online	0	SN（FAB）1F东部弱电机房 122#	\N	\N	\N	\N	\N	\N	63	2022-10-08 08:35:45	2024-05-28 22:00:03	\N	1033	SN202110521080010305	94095e6e70864836965d54b2619b482c	192.168.2.6	\N	244	SN（FAB）1F东部弱电机房 122#	0	0	f	1665218557	0	0	50	2	3	78	\N	\N	\N	\N
1039	ERC远端01-6#	远端机	online	0	CW8 1F 弱电机房 105#	\N	\N	\N	\N	\N	\N	63	2022-10-08 08:35:45	2024-05-28 22:00:03	\N	1033	SN202110521080010306	15002a4ab1a84229a662b96d69c4f9a6	192.168.2.7	\N	245	CW8 1F 弱电机房 105#	0	0	f	1665218557	0	0	50	2	3	79	\N	\N	\N	\N
1040	ERC远端01-7#	远端机	online	0	GEN8 2F 弱电机房 211#	\N	\N	\N	\N	\N	\N	63	2022-10-08 08:35:45	2024-05-28 22:00:03	\N	1033	SN202110521080010307	62c98fc43dcb4c7ea1bf477cecda2f87	192.168.2.8	\N	246	GEN8 2F 弱电机房 211#	0	0	f	1665218556	0	0	50	2	3	80	\N	\N	\N	\N
1041	ERC远端01-8#	远端机	online	0	HPM8 1F 弱电机房 102#	\N	\N	\N	\N	\N	\N	63	2022-10-08 08:35:45	2024-05-28 22:00:03	\N	1033	SN202110521080010308	0fb8923cad604287b02cd678a52569dd	192.168.2.9	\N	247	HPM8 1F 弱电机房 102#	0	0	f	1665218565	0	0	50	2	3	81	\N	\N	\N	\N
1042	ERC远端01-9#	远端机	online	0	GWH8 4F 弱电机房 410#	\N	\N	\N	\N	\N	\N	63	2022-10-08 08:35:45	2024-05-28 22:00:03	\N	1033	SN202110521080010309	4fb3bbe57b2d4f46bfe929f7f1cf78b3	192.168.2.10	\N	248	GWH8 4F 弱电机房 410#	0	0	f	1665218564	0	0	50	2	3	82	\N	\N	\N	\N
1043	ERC远端01-10#	远端机	online	0	GWH8 4F 弱电机房 410#	\N	\N	\N	\N	\N	\N	63	2022-10-08 08:35:45	2024-05-28 22:00:03	\N	1033	SN202110521080010310	c4e3fc2cc30a4e56bb03a1abe115e55b	192.168.2.11	\N	249	GWH8 4F 弱电机房 410#	0	0	f	1665218563	0	0	50	2	3	83	\N	\N	\N	\N
1044	ERC远端01-11#	远端机	online	0	PS8 1F 弱电机房103#	\N	\N	\N	\N	\N	\N	63	2022-10-08 08:35:45	2024-05-28 22:00:03	\N	1033	SN202110521080010311	7dbfd2f02d024a62a093fc4d8d98f7c0	192.168.2.12	\N	250	PS8 1F 弱电机房103#	0	0	f	1665218563	0	0	50	2	3	84	\N	\N	\N	\N
1045	ERC远端01-12#	远端机	online	0	CUB8 6F 弱电机房607#	\N	\N	\N	\N	\N	\N	63	2022-10-08 08:35:45	2024-05-28 22:00:03	\N	1033	SN202110521080010312	4741af45e26740f693a7b12b1a41e9e9	192.168.2.13	\N	251	CUB8 6F 弱电机房607#	0	0	f	1665218562	0	0	50	2	3	85	\N	\N	\N	\N
1104	DMR数字智能信道机 400MHz 25W	信道机	online		ERC管理中心机房，无线通信机柜	\N	\N	\N	\N	\N	\N	2	2022-04-07 12:03:09	2024-05-28 22:00:03	\N	\N	\N	\N	212.2.129.54	80	1699	ERC管理中心机房，无线通信机柜			f	\N	ERC主站001#		50	6	6	78	\N	\N	\N	\N
1105	DMR数字智能信道机 400MHz 25W	信道机	online		ERC管理中心机房，无线通信机柜	\N	\N	\N	\N	\N	\N	2	2022-04-07 12:03:09	2024-05-28 22:00:03	\N	\N	\N	\N	212.2.129.55	80	1700	ERC管理中心机房，无线通信机柜			f	\N	ERC从站002#		50	6	6	78	\N	\N	\N	\N
1106	定向耦合合路器 400MHz	合路器	online		ERC管理中心机房，无线通信机柜	\N	\N	\N	\N	\N	\N	10	2022-04-07 12:03:09	2024-05-28 22:00:03	\N	\N	\N	\N		\N	1701	ERC管理中心机房，无线通信机柜			f	\N	ERC2合路		50	6	6	78	\N	\N	\N	\N
1107	分路器 350-430MHz	分路器	online		ERC管理中心机房，无线通信机柜	\N	\N	\N	\N	\N	\N	14	2022-04-07 12:03:09	2024-05-28 22:00:03	\N	\N	\N	\N		\N	1702	ERC管理中心机房，无线通信机柜			f	\N	ERC2分路		50	6	6	78	\N	\N	\N	\N
1108	双工器 400MHz	双工器	online		ERC管理中心机房，无线通信机柜	\N	\N	\N	\N	\N	\N	22	2022-04-07 12:03:09	2024-05-28 22:00:03	\N	\N	\N	\N		\N	1703	ERC管理中心机房，无线通信机柜			f	\N	ERC双工器		50	6	6	78	\N	\N	\N	\N
2008	物业主站#	信道机	online		消防控制室总机房 4#机柜	\N	\N	\N	\N	\N	\N	1	2022-09-13 09:20:35	2024-05-28 22:00:03	\N	\N	AZR10QBGANQ1AN	1ec40f167c624b19b1e9830f78d53561	192.168.1.2	\N	1	消防控制室总机房 4#机柜			f	1666937244			50	5	9	146	\N	\N	\N	\N
2010	DMR数字智能信道机 350MHz 25W -3	信道机	online		消防控制室总机房 4#机柜	\N	\N	\N	\N	\N	\N	57	2022-09-13 09:20:35	2024-05-28 22:00:03	\N	\N	AZR10QBGANQ3AN	14e917e8cc2940608e2d23840033b68d	192.168.1.4	\N	3	消防控制室总机房 4#机柜			f	1665365474			50	1	80	\N	\N	\N	\N	\N
2011	分路器 350-430MHz	分路器	online		消防控制室总机房 4#机柜	\N	\N	\N	\N	\N	\N	17	2022-09-13 09:20:35	2024-05-28 22:00:03	\N	\N	EDE1BU4xCZ1	6c14178b9a1b4e12a9a8818ee6d0c423	192.168.1.13	\N	4	消防控制室总机房 4#机柜			f	1665365475			50	1	80	\N	\N	\N	\N	\N
2012	定向耦合合路器 350MHz	合路器	online		消防控制室总机房 4#机柜	\N	\N	\N	\N	\N	\N	19	2022-09-13 09:20:35	2024-05-28 22:00:03	\N	\N	ECM1B042CZ2	d18ba61f8357437895fc76f1a485984d	192.168.1.15	\N	5	消防控制室总机房 4#机柜			f	1665365481			50	1	80	\N	\N	\N	\N	\N
2013	双工器 350MHz	双工器	online		消防控制室总机房 4#机柜	\N	\N	\N	\N	\N	\N	33	2022-09-13 09:20:35	2024-05-28 22:00:03	\N	\N	EDUPB5H1CZ1	883c466c46c64ba5b90af69757b602e9	192.168.1.16	\N	6	消防控制室总机房 4#机柜			f	1665365481			50	1	80	\N	\N	\N	\N	\N
2022	光远端机 1-1	远端机	online		1H内侧	\N	\N	\N	\N	\N	\N	63	2022-09-13 09:20:35	2024-05-28 22:00:03	\N	2014	SN2021123SI3300101	d90c02e725b2447cb6d9b1428c67cb0e	192.168.1.23	\N	15	1H内侧			f	1665365487			50	1	80	\N	\N	\N	\N	\N
2023	光远端机 1-2	远端机	online		1H外侧	\N	\N	\N	\N	\N	\N	63	2022-09-13 09:20:35	2024-05-28 22:00:03	\N	2014	SN2021123SI33001018	d9f96a59288d4d0cbbde86bed5f0aa96	192.168.1.25	\N	16	1H外侧			f	1665365488			50	1	80	\N	\N	\N	\N	\N
2024	光远端机 1-3	远端机	online		2H内侧	\N	\N	\N	\N	\N	\N	63	2022-09-13 09:20:35	2024-05-28 22:00:03	\N	2014	SN2021123SI33001019	7b2bb7154dfa48a4a785b52ead801c33	192.168.1.26	\N	17	2H内侧			f	1665365488			50	1	80	\N	\N	\N	\N	\N
2025	光远端机 1-4	远端机	online		2H外侧	\N	\N	\N	\N	\N	\N	63	2022-09-13 09:20:35	2024-05-28 22:00:03	\N	2014	SN2021123SI33001020	087e9b86af8d41c189023865c6ab5bde	192.168.1.27	\N	18	2H外侧			f	1665365488			50	1	80	\N	\N	\N	\N	\N
2026	光远端机 2-1	远端机	online		3H内侧	\N	\N	\N	\N	\N	\N	63	2022-09-13 09:20:35	2024-05-28 22:00:03	\N	2015	SN2021123SI33001021	41efa7a210924a3698b3fab0b1863b2a	192.168.1.28	\N	19	3H内侧			f	1665365489			50	1	80	\N	\N	\N	\N	\N
2027	光远端机2-2	远端机	online		3H外侧	\N	\N	\N	\N	\N	\N	63	2022-09-13 09:20:35	2024-05-28 22:00:03	\N	2015	SN2021123SI33001022	559194bb87524b6d8f0a846397dc3759	192.168.1.29	\N	20	3H外侧			f	1665365490			50	1	80	\N	\N	\N	\N	\N
2028	光远端机  2-3	远端机	online		4H内侧	\N	\N	\N	\N	\N	\N	63	2022-09-13 09:20:35	2024-05-28 22:00:03	\N	2015	SN2021123SI33001023	0a152e1496c84a40af9d73d3384695fc	192.168.1.30	\N	21	4H内侧			f	1665365485			50	1	80	\N	\N	\N	\N	\N
2029	光远端机 2-4	远端机	online		4H外侧	\N	\N	\N	\N	\N	\N	63	2022-09-13 09:20:35	2024-05-28 22:00:03	\N	2015	SN2021123SI33001024	91221ed005a742599708acb6768e9ff8	192.168.1.31	\N	22	4H外侧			f	1665365485			50	1	80	\N	\N	\N	\N	\N
2030	光远端机 3-1	远端机	online		5H内侧	\N	\N	\N	\N	\N	\N	63	2022-09-13 09:20:35	2024-05-28 22:00:03	\N	2016	SN2021123SI33001027	46b66fa91c8f4d8f9129edafd6a5ad5f	192.168.1.32	\N	23	5H内侧			f	1665365484			50	1	80	\N	\N	\N	\N	\N
2031	光远端机 3-2	远端机	online		5H外侧	\N	\N	\N	\N	\N	\N	63	2022-09-13 09:20:35	2024-05-28 22:00:03	\N	2016	SN2021123SI33001029	b0ca5502669f4ecb89e70b5e31ca1892	192.168.1.33	\N	24	5H外侧			f	1665365484			50	1	80	\N	\N	\N	\N	\N
2032	光远端机 3-3	远端机	online		6H内侧	\N	\N	\N	\N	\N	\N	63	2022-09-13 09:20:35	2024-05-28 22:00:03	\N	2016	SN2021123SI33001028	32877fafee7f45caa3c0a5b86adc5ce2	192.168.1.34	\N	25	6H内侧			f	1665365495			50	1	80	\N	\N	\N	\N	\N
2033	光远端机 3-4	远端机	online		6H外侧	\N	\N	\N	\N	\N	\N	63	2022-09-13 09:20:35	2024-05-28 22:00:03	\N	2016	SN2021123SI33001030	2da9e108b39943a08e28764522c274ab	192.168.1.35	\N	26	6H外侧			f	1665365494			50	1	80	\N	\N	\N	\N	\N
2034	光远端机 4-1	远端机	online		7H内侧	\N	\N	\N	\N	\N	\N	63	2022-09-13 09:20:35	2024-05-28 22:00:03	\N	2017	SN2021123SI33001031	c007464c717f478ea3e89fb63bd5f3ff	192.168.1.39	\N	27	7H内侧			f	1665365494			50	1	80	\N	\N	\N	\N	\N
2035	光远端机 4-2	远端机	online		7H内侧	\N	\N	\N	\N	\N	\N	63	2022-09-13 09:20:35	2024-05-28 22:00:03	\N	2017	SN2021123SI33001032	45745565595a49719ba9f29a8c3d8a86	192.168.1.41	\N	28	7H内侧			f	1665365493			50	1	80	\N	\N	\N	\N	\N
2036	光远端机4-3	远端机	online		8H内侧	\N	\N	\N	\N	\N	\N	63	2022-09-13 09:20:35	2024-05-28 22:00:03	\N	2017	SN2021123SI33001033	4c7e2990095a4393a678a91ebbb49ebe	192.168.1.42	\N	29	8H内侧			f	1665365493			50	1	80	\N	\N	\N	\N	\N
2037	光远端机 4-4	远端机	online		8H外侧	\N	\N	\N	\N	\N	\N	63	2022-09-13 09:20:35	2024-05-28 22:00:03	\N	2017	SN2021123SI33001042	67743765d7dd43f4aa9379a4d649af08	192.168.1.40	\N	30	8H外侧			f	1665365493			50	1	80	\N	\N	\N	\N	\N
2038	光远端机 4-5	远端机	online		G1	\N	\N	\N	\N	\N	\N	63	2022-09-13 09:20:35	2024-05-28 22:00:03	\N	2017	SN2021123SI33001034	9c55367f6d254aebbf4f9ec1af95109f	192.168.1.43	\N	31	G1			f	1665365492			50	1	80	\N	\N	\N	\N	\N
2039	光远端机 5-1	远端机	online		G2	\N	\N	\N	\N	\N	\N	63	2022-09-13 09:20:35	2024-05-28 22:00:03	\N	2018	SN2021123SI33001035	dff24c8f83d04538b0550265dbe2f1b2	192.168.1.44	\N	32	G2			f	1665365492			50	1	80	\N	\N	\N	\N	\N
2040	光远端机 5-2	远端机	online		G3	\N	\N	\N	\N	\N	\N	63	2022-09-13 09:20:35	2024-05-28 22:00:03	\N	2018	SN2021123SI33001036	63082794f3d34284a556a54c96559620	192.168.1.45	\N	33	G3			f	1665365491			50	1	80	\N	\N	\N	\N	\N
2041	光远端机 5-3	远端机	online		N	\N	\N	\N	\N	\N	\N	63	2022-09-13 09:20:35	2024-05-28 22:00:03	\N	2018	SN2021123SI33001037	a867696173374580b93cfebfde89cb48	192.168.1.46	\N	34	N			f	1665365491			50	1	80	\N	\N	\N	\N	\N
2042	光远端机5-4	远端机	online		E	\N	\N	\N	\N	\N	\N	63	2022-09-13 09:20:35	2024-05-28 22:00:03	\N	2018	SN2021123SI33001038	9b43c06d701642a19c3c53f7a4862fea	192.168.1.47	\N	35	E			f	1665365506			50	1	80	\N	\N	\N	\N	\N
2043	光远端机 6-1	远端机	online		W	\N	\N	\N	\N	\N	\N	63	2022-09-13 09:20:35	2024-05-28 22:00:03	\N	2019	SN2021123SI33001039	c588e1079bc541e8b76e73cf3a36c823	192.168.1.48	\N	36	W			f	1665365505			50	1	80	\N	\N	\N	\N	\N
2044	光远端机 6-2	远端机	online		E1b	\N	\N	\N	\N	\N	\N	63	2022-09-13 09:20:35	2024-05-28 22:00:03	\N	2019	SN2021123SI33001040	e31b37f8f9e3408db71f5f7988208656	192.168.1.49	\N	37	E1b			f	1665365504			50	1	80	\N	\N	\N	\N	\N
2045	光远端机 6-3	远端机	online		E1c	\N	\N	\N	\N	\N	\N	63	2022-09-13 09:20:35	2024-05-28 22:00:03	\N	2019	SN2021123SI33001041	0cde34eafcc0470cb53d6d471e14e06b	192.168.1.50	\N	38	E1c			f	1665365504			50	1	80	\N	\N	\N	\N	\N
2046	光远端机 6-4	远端机	online		E1d	\N	\N	\N	\N	\N	\N	63	2022-09-13 09:20:35	2024-05-28 22:00:03	\N	2019	SN2021123SI33001043	94e8b01e87ae4589aa1f5967c1ca2974	192.168.1.51	\N	39	E1d			f	1665365503			50	1	80	\N	\N	\N	\N	\N
2047	光远端机 7-1	远端机	online		E2a	\N	\N	\N	\N	\N	\N	63	2022-09-13 09:20:35	2024-05-28 22:00:03	\N	2020	SN2021123SI33001044	bcee69ebff144c7dbef88df2ffb0a2fa	192.168.1.52	\N	40	E2a			f	1665365503			50	1	80	\N	\N	\N	\N	\N
2048	光远端机 7-2	远端机	online		E2b	\N	\N	\N	\N	\N	\N	63	2022-09-13 09:20:35	2024-05-28 22:00:03	\N	2020	SN2021123SI33001045	282bf3e944ab4d5f874c4156cbeda948	192.168.1.53	\N	41	E2b			f	1665365502			50	1	80	\N	\N	\N	\N	\N
2049	光远端机 7-4	远端机	online		E2d	\N	\N	\N	\N	\N	\N	63	2022-09-13 09:20:35	2024-05-28 22:00:03	\N	2020	SN2021123SI33001047	50fa335967df41a4b8264f1b4b0ed914	192.168.1.55	\N	42	E2d			f	1665365502			50	1	80	\N	\N	\N	\N	\N
2050	光远端机 8-1	远端机	online		AO馆左侧	\N	\N	\N	\N	\N	\N	63	2022-09-13 09:20:35	2024-05-28 22:00:03	\N	2021	SN2021123SI33001048	ae24af2b97494518b296c4da22dea02a	192.168.1.56	\N	43	AO馆左侧			f	1665365501			50	1	80	\N	\N	\N	\N	\N
2051	光远端机 8-2	远端机	online		AO馆中侧	\N	\N	\N	\N	\N	\N	63	2022-09-13 09:20:35	2024-05-28 22:00:03	\N	2021	SN2021123SI33001049	34586ee70b7240f89ad1b64f516fb712	192.168.1.57	\N	44	AO馆中侧			f	1665365501			50	1	80	\N	\N	\N	\N	\N
2052	光远端机 8-3	远端机	online		AO馆右侧	\N	\N	\N	\N	\N	\N	63	2022-09-13 09:20:35	2024-05-28 22:00:03	\N	2021	SN2021123SI33001050	3155105097db41f382ddcc5c59bc244b	192.168.1.58	\N	45	AO馆右侧			f	1665365510			50	1	80	\N	\N	\N	\N	\N
2053	光远端机 8-4	远端机	online		BO馆左侧	\N	\N	\N	\N	\N	\N	63	2022-09-13 09:20:35	2024-05-28 22:00:03	\N	2021	SN2021123SI33001059	d32e43a25546483da202dc0502968b08	192.168.1.59	\N	46	BO馆左侧			f	1665365510			50	1	80	\N	\N	\N	\N	\N
2054	光远端机 8-5	远端机	online		BO馆中侧	\N	\N	\N	\N	\N	\N	63	2022-09-13 09:20:35	2024-05-28 22:00:03	\N	2021	SN2021123SI33001052	95d7c3f1d3c04f709cb3c1c1258a5372	192.168.1.60	\N	47	BO馆中侧			f	1665365510			50	1	80	\N	\N	\N	\N	\N
2055	光远端机 8-6	远端机	online		BO馆右侧	\N	\N	\N	\N	\N	\N	63	2022-09-13 09:20:35	2024-05-28 22:00:03	\N	2021	SN2021123SI33001061	37af75931bed45f2a74a3b4c6f7d62db	192.168.1.61	\N	48	BO馆右侧			f	1665365509			50	1	80	\N	\N	\N	\N	\N
2056	光远端机 8-7	远端机	online		CO馆左侧	\N	\N	\N	\N	\N	\N	63	2022-09-13 09:20:35	2024-05-28 22:00:03	\N	2021	SN2021123SI33001054	5c0519d4d1d74ea09ee3560fc35780b3	192.168.1.62	\N	49	CO馆左侧			f	1665365509			50	1	80	\N	\N	\N	\N	\N
2057	光远端机 8-8	远端机	online		CO馆右侧	\N	\N	\N	\N	\N	\N	63	2022-09-13 09:20:35	2024-05-28 22:00:03	\N	2021	SN2021123SI33001055	5909caa9aeb741c19ce26b88f4adf4b1	192.168.1.63	\N	50	CO馆右侧			f	1665365508			50	1	80	\N	\N	\N	\N	\N
2058	光远端机 8-9	远端机	online		CO馆中侧	\N	\N	\N	\N	\N	\N	63	2022-09-13 09:20:35	2024-05-28 22:00:03	\N	2021	SN2021123SI33001056	f2b5bbf35b634ee28e8e0c2160a2e193	192.168.1.64	\N	51	CO馆中侧			f	1665365507			50	1	80	\N	\N	\N	\N	\N
2060	物业近端01# 	近端机	online	0	消防控制室总机房 5#机柜	\N	\N	\N	\N	\N	\N	10	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	\N	SN202110521080010056	c85595226abb4cdc99e836009bcd8b30	192.168.1.67	\N	64	消防控制室总机房 5#机柜	0	0	f	1665304001	0	0	50	1	2	63	\N	\N	\N	\N
2061	物业近端02#	近端机	online	0	消防控制室总机房 5#机柜	\N	\N	\N	\N	\N	\N	10	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	\N	SN202110521080010057	4c72955fb9e943ffa5907b12bbea18e8	192.168.1.68	\N	65	消防控制室总机房 5#机柜	0	0	f	1665304001	0	0	50	1	2	\N	\N	\N	\N	\N
2062	物业近端03#	近端机	online	0	消防控制室总机房 5#机柜	\N	\N	\N	\N	\N	\N	10	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	\N	SN202110521080010058	8fbbca4d32384710a4db9e6b2d796c77	192.168.1.69	\N	66	消防控制室总机房 5#机柜	0	0	f	1665284022	0	0	50	1	2	\N	\N	\N	\N	\N
2063	物业近端04#	近端机	online	0	消防控制室总机房 5#机柜	\N	\N	\N	\N	\N	\N	10	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	\N	SN202110521080010060	44d4a4b83dc149eab4b92ae04c296f9e	192.168.1.71	\N	68	消防控制室总机房 5#机柜	0	0	f	1665284022	0	0	50	1	2	\N	\N	\N	\N	\N
2064	物业近端05#	近端机	online	0	消防控制室总机房 5#机柜	\N	\N	\N	\N	\N	\N	10	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	\N	SN202110521080010061	60707f757d2c410e91574745629078fa	192.168.1.73	\N	69	消防控制室总机房 5#机柜	0	0	f	1665304017	0	0	50	1	2	\N	\N	\N	\N	\N
2065	物业近端06#	近端机	online	0	消防控制室总机房 5#机柜	\N	\N	\N	\N	\N	\N	10	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	\N	SN202110521080010062	3476c314dc5b46018f512838dc0c7eb6	192.168.1.74	\N	70	消防控制室总机房 5#机柜	0	0	f	1665304018	0	0	50	1	2	\N	\N	\N	\N	\N
2066	物业近端07#	近端机	online	0	消防控制室总机房 5#机柜	\N	\N	\N	\N	\N	\N	10	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	\N	SN202110521080010063	52072b4ca2d744d0b29a3175126a641a	192.168.1.75	\N	71	消防控制室总机房 5#机柜	0	0	f	1665284021	0	0	50	1	2	\N	\N	\N	\N	\N
2067	消防指挥	信道机	online	0	消防控制室总机房 4#机柜	\N	\N	\N	\N	\N	\N	2	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	\N	AZR10QBGANQ1AN02	cd575a3bddd54d9a9be200b0fb1f56b5	192.168.1.2	\N	2	消防控制室总机房 4#机柜	0	0	f	1665304355	0	0	50	1	1	\N	\N	\N	\N	\N
2068	消防战斗2 	信道机	online	0	消防控制室总机房 4#机柜	\N	\N	\N	\N	\N	\N	2	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	\N	AZR10QBGANQ1AN01	c99d3c394c4c4f28aaf9245c679f38af	192.168.1.4	\N	4	消防控制室总机房 4#机柜	0	0	f	1665304355	0	0	50	1	1	\N	\N	\N	\N	\N
2069	消防近端01# 	近端机	online	0	消防控制室总机房 4#机柜	\N	\N	\N	\N	\N	\N	10	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	\N	SN202110521080010001	bb96825819b0424ba4b67307aa1f47fc	192.168.1.5	\N	5	消防控制室总机房 4#机柜	0	0	f	1665284029	0	0	50	1	1	\N	\N	\N	\N	\N
2070	消防近端02# 	近端机	online	0	消防控制室总机房 4#机柜	\N	\N	\N	\N	\N	\N	10	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	\N	SN202110521080010002	054865ed2997422e936462441efc9576	192.168.1.6	\N	6	消防控制室总机房 4#机柜	0	0	f	1665284029	0	0	50	1	1	\N	\N	\N	\N	\N
2071	消防近端03# 	近端机	online	0	消防控制室总机房 4#机柜	\N	\N	\N	\N	\N	\N	10	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	\N	SN202110521080010003	4969d068b0584f4a8bb1f535f3c07a56	192.168.1.7	\N	7	消防控制室总机房 4#机柜	0	0	f	1665284028	0	0	50	1	1	\N	\N	\N	\N	\N
2072	消防近端04#	近端机	online	0	消防控制室总机房 4#机柜	\N	\N	\N	\N	\N	\N	10	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	\N	SN202110521080010004	7990d36bd5474d0490eeb41ba4e4db58	192.168.1.8	\N	8	消防控制室总机房 4#机柜	0	0	f	1665284028	0	0	50	1	1	\N	\N	\N	\N	\N
2073	消防近端05# 	近端机	online	0	消防控制室总机房 5#机柜	\N	\N	\N	\N	\N	\N	10	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	\N	SN202110521080010005	1b0d7996d4c242d8926433002addf6bc	192.168.1.9	\N	9	消防控制室总机房 5#机柜	0	0	f	1665284028	0	0	50	1	1	\N	\N	\N	\N	\N
2074	消防近端06# 	近端机	online	0	消防控制室总机房 5#机柜	\N	\N	\N	\N	\N	\N	10	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	\N	SN202110521080010006	7c869416bb5c48908d90d40292db34ba	192.168.1.10	\N	10	消防控制室总机房 5#机柜	0	0	f	1665284027	0	0	50	1	1	\N	\N	\N	\N	\N
2075	消防近端07# 	近端机	online	0	消防控制室总机房 5#机柜	\N	\N	\N	\N	\N	\N	10	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	\N	SN202110521080010007	13bf69c0aa0b466eae21e32ae10aeac8	192.168.1.11	\N	11	消防控制室总机房 5#机柜	0	0	f	1665284027	0	0	50	1	1	\N	\N	\N	\N	\N
2076	消防近端08# 	近端机	online	0	消防控制室总机房 5#机柜	\N	\N	\N	\N	\N	\N	10	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	\N	SN202110521080010008	41f570479633448f9bd7eaa2efde6a3c	192.168.1.12	\N	12	消防控制室总机房 5#机柜	0	0	f	1665284026	0	0	50	1	1	\N	\N	\N	\N	\N
2077	物业远端01-1#	远端机	online	0	1号馆西侧 A385机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2060	SN202110521080010064	9a36ebb9bd83407d839402bf0c605264	192.168.1.76	\N	75	1号馆西侧 A385机房	0	0	f	1665284030	0	0	50	1	2	\N	\N	\N	\N	\N
2078	物业远端01-2#	远端机	online	0	1号馆东侧 A386机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2060	SN202110521080010065	80c41a113a884957acd4773de745f3d9	192.168.1.77	\N	76	1号馆东侧 A386机房	0	0	f	1665284026	0	0	50	1	2	\N	\N	\N	\N	\N
2079	物业远端01-3#	远端机	online	0	2号馆西侧 B265机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2060	SN202110521080010066	ed893a6a886b46d0a33b70ac5894ca80	192.168.1.78	\N	77	2号馆西侧 B265机房	0	0	f	1665284036	0	0	50	1	2	\N	\N	\N	\N	\N
2080	物业远端01-4#	远端机	online	0	消防控制室总机房 5#机柜	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2060	SN202110521080010067	0b19504fa43a4836bbcc4b3e34091b12	192.168.1.79	\N	78	消防控制室总机房 5#机柜	0	0	f	1665378266	0	0	50	1	2	\N	\N	\N	\N	\N
2081	物业远端02-1#	远端机	online	0	2号馆东侧 B556机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2061	SN202110521080010068	57c996fb28904c0eb679e760fff83379	192.168.1.80	\N	79	2号馆东侧 B556机房	0	0	f	1665378267	0	0	50	1	2	\N	\N	\N	\N	\N
2082	物业远端02-2#	远端机	online	0	3号馆北侧 C789机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2061	SN202110521080010069	e3f171d5b0c24c98a04e8a8c17f89db7	192.168.1.81	\N	81	3号馆北侧 C789机房	0	0	f	1665378267	0	0	50	1	2	\N	\N	\N	\N	\N
2083	物业远端02-3#	远端机	online	0	4号馆南侧 D298机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2061	SN202110521080010070	b46af2ea6030470fa0cdc0d21ef7d425	192.168.1.82	\N	82	4号馆南侧 D298机房	0	0	f	1665378268	0	0	50	1	2	\N	\N	\N	\N	\N
2084	物业远端02-4#	远端机	online	0	5号馆西侧 E697机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2061	SN202110521080010071	5fd772ff590f4c3f8fad0788b06058a6	192.168.1.83	\N	83	5号馆西侧 E697机房	0	0	f	1665284034	0	0	50	1	2	\N	\N	\N	\N	\N
2085	物业远端03-1#	远端机	online	0	6号馆东侧 F668机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2062	SN202110521080010072	57cc0f6a8c9f491d8f6670f4f1b76c1c	192.168.1.84	\N	84	6号馆东侧 F668机房	0	0	f	1665284036	0	0	50	1	2	\N	\N	\N	\N	\N
2086	物业远端03-2#	远端机	online	0	6号馆西侧 F067机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2062	SN202110521080010073	1bcffd025a154da3b8014a00bf2a30b3	192.168.1.85	\N	85	6号馆西侧 F067机房	0	0	f	1665284033	0	0	50	1	2	\N	\N	\N	\N	\N
2087	物业远端03-3#	远端机	online	0	7号馆南侧 G877机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2062	SN202110521080010074	0584c2ca91b64ba7b8910890c870955b	192.168.1.86	\N	86	7号馆南侧 G877机房	0	0	f	1665284032	0	0	50	1	2	\N	\N	\N	\N	\N
2088	物业远端03-4#	远端机	online	0	7号馆南侧 G877机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2062	SN202110521080010075	e5ba7102d6724f6dac765d3a8f7e8549	192.168.1.87	\N	87	7号馆南侧 G877机房	0	0	f	1665284032	0	0	50	1	2	\N	\N	\N	\N	\N
2089	物业远端04-1#	远端机	online	0	7号馆北侧 G124机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2063	SN202110521080010076	354be1b0bd604f14af6349368a4bb606	192.168.1.88	\N	88	7号馆北侧 G124机房	0	0	f	1665284072	0	0	50	1	2	\N	\N	\N	\N	\N
2090	物业远端04-2#	远端机	online	0	8号馆南侧 H234机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2063	SN202110521080010077	b9bad2a7f77b4d01b57bf516b9edae60	192.168.1.89	\N	89	8号馆南侧 H234机房	0	0	f	1665284071	0	0	50	1	2	\N	\N	\N	\N	\N
2091	物业远端04-3#	远端机	online	0	8号馆北侧 H333机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2063	SN202110521080010078	b26a5e3b348e4f5ba5c65b8c0e546aaf	192.168.1.90	\N	90	8号馆北侧 H333机房	0	0	f	1665284071	0	0	50	1	2	\N	\N	\N	\N	\N
2092	物业远端04-4#	远端机	online	0	EH东厅1F  EH586机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2063	SN202110521080010079	54b352d7369447a996ac4f61fa18cdfb	192.168.1.91	\N	91	EH东厅1F  EH586机房	0	0	f	1665284070	0	0	50	1	2	\N	\N	\N	\N	\N
2093	物业远端05-1#	远端机	online	0	NH北厅1F NH678机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2064	SN202110521080010080	a654e52c1b8e488b8d6a46bb431f330c	192.168.1.92	\N	92	NH北厅1F NH678机房	0	0	f	1665284069	0	0	50	1	2	\N	\N	\N	\N	\N
2094	物业远端05-2#	远端机	online	0	WH西厅1F WH778机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2064	SN202110521080010081	ddf69ee04b624d49abc314aa884a5291	192.168.1.93	\N	93	WH西厅1F WH778机房	0	0	f	1665284068	0	0	50	1	2	\N	\N	\N	\N	\N
2095	物业远端05-3#	远端机	online	0	SH南厅1F SH878机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2064	SN202110521080010082	2ec6602d8943449189b02bd206fae71d	192.168.1.94	\N	94	SH南厅1F SH878机房	0	0	f	1665284068	0	0	50	1	2	\N	\N	\N	\N	\N
2096	物业远端05-4#	远端机	online	0	办公楼A座4F CA439弱电井	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2064	SN202110521080010083	8b0b2cf6c5dd44ca9b7b2f0bea10961d	192.168.1.95	\N	95	办公楼A座4F CA439弱电井	0	0	f	1665284067	0	0	50	1	2	\N	\N	\N	\N	\N
2097	物业远端06-1#	远端机	online	0	办公楼B座3F CB338弱电井	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2065	SN202110521080010084	b4acc314f33f49e0b929c11f88719eaa	192.168.1.96	\N	96	办公楼B座3F CB338弱电井	0	0	f	1665284067	0	0	50	1	2	\N	\N	\N	\N	\N
2098	物业远端06-2#	远端机	online	0	办公楼C座4F CC430弱电井	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2065	SN202110521080010085	98db5b53a3494449afe9af4710d078b5	192.168.1.97	\N	97	办公楼C座4F CC430弱电井	0	0	f	1665284066	0	0	50	1	2	\N	\N	\N	\N	\N
2099	物业远端06-3#	远端机	online	0	办公楼D座5F CD530弱电井	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2065	SN202110521080010086	6724c94a1ad347b78b38473a40cc998b	192.168.1.98	\N	98	办公楼D座5F CD530弱电井	0	0	f	1665284065	0	0	50	1	2	\N	\N	\N	\N	\N
2100	物业远端06-4#	远端机	online	0	商业圈西侧1F ZY103机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2065	SN202110521080010087	4cfc1e43f0a44a48bbb9de95a984c451	192.168.1.99	\N	99	商业圈西侧1F ZY103机房	0	0	f	1665284063	0	0	50	1	2	\N	\N	\N	\N	\N
2101	物业远端07-1#	远端机	online	0	商业圈西侧1F ZY176机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2066	SN202110521080010088	151c651ff32c443b8e2d25e8287a2ef8	192.168.1.100	\N	100	商业圈西侧1F ZY176机房	0	0	f	1665284062	0	0	50	1	2	\N	\N	\N	\N	\N
2102	物业远端07-2#	远端机	online	0	EH连廊1F  EH599机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2066	SN202110521080010089	8d400ee5fd12409bac848b0ac3a9fede	192.168.1.101	\N	101	EH连廊1F  EH599机房	0	0	f	1665284062	0	0	50	1	2	\N	\N	\N	\N	\N
2103	物业远端07-3#	远端机	online	0	NH连廊1F  NH615机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2066	SN202110521080010090	7d88632cb8c6419ba5ee4d8d9d3d2d67	192.168.1.102	\N	102	NH连廊1F  NH615机房	0	0	f	1665284061	0	0	50	1	2	\N	\N	\N	\N	\N
2104	物业远端07-4#	远端机	online	0	WH连廊1F  WH712机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2066	SN202110521080010091	fab2d072ce9c4bbaafcbc3b660f2f359	192.168.1.103	\N	103	WH连廊1F  WH712机房	0	0	f	1665284061	0	0	50	1	2	\N	\N	\N	\N	\N
2105	消防远端01-1#	远端机	online	0	1H内侧	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2069	SN202110521080010018	8b45891c447e4b809ec2151cc252adef	192.168.1.22	\N	22	1H内侧	0	0	f	1665284061	0	0	50	1	1	33	\N	\N	\N	\N
2106	消防远端01-2#	远端机	online	0	1H外侧	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2069	SN202110521080010019	82a24ba448fb4039956aef256081620c	192.168.1.23	\N	23	1H外侧	0	0	f	1665284060	0	0	50	1	1	34	\N	\N	\N	\N
2107	消防远端01-3#	远端机	online	0	2内侧	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2069	SN202110521080010020	fb5b3669a67543cf8114e3db45689bb8	192.168.1.24	\N	24	2内侧	0	0	f	1665284060	0	0	50	1	1	35	\N	\N	\N	\N
2108	消防远端01-4#	远端机	online	0	2外侧	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2069	SN202110521080010021	ba644ad71cd340ec87791646ea5a93a9	192.168.1.26	\N	25	2外侧	0	0	f	1665284060	0	0	50	1	1	36	\N	\N	\N	\N
2109	消防远端02-1#	远端机	online	0	3H内侧	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2070	SN202110521080010022	803d9a42308942b38af913ff7b6c861c	192.168.1.28	\N	26	3H内侧	0	0	f	1665284057	0	0	50	1	1	37	\N	\N	\N	\N
2110	消防远端02-2#	远端机	online	0	3H外侧	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2070	SN202110521080010023	fb7913c258874e9fa8053eca76ba30d4	192.168.1.29	\N	27	3H外侧	0	0	f	1665284057	0	0	50	1	1	38	\N	\N	\N	\N
2111	消防远端02-3#	远端机	online	0	4H内侧	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2070	SN202110521080010024	96cfbfcf2d0c462fb49bd2da253fb527	192.168.1.30	\N	28	4H内侧	0	0	f	1665284056	0	0	50	1	1	39	\N	\N	\N	\N
2112	消防远端02-4#	远端机	online	0	4H外侧	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2070	SN202110521080010025	8d641076718a45408337b5d936f9ae98	192.168.1.31	\N	29	4H外侧	0	0	f	1665284056	0	0	50	1	1	40	\N	\N	\N	\N
2113	消防远端03-1#	远端机	online	0	5H内侧	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2071	SN202110521080010026	963b708575d34aaf93d62a59853ce5ae	192.168.1.32	\N	30	5H内侧	0	0	f	1665284055	0	0	50	1	1	41	\N	\N	\N	\N
2114	消防远端03-2#	远端机	online	0	5H外侧	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2071	SN202110521080010027	fc07d9f472f24cb09911fed112daabd4	192.168.1.33	\N	31	5H外侧	0	0	f	1665284055	0	0	50	1	1	42	\N	\N	\N	\N
2115	消防远端03-3#	远端机	online	0	6H内侧	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2071	SN202110521080010028	0bcef6c40ef44b17bf60dcb589d49bb3	192.168.1.34	\N	32	6H内侧	0	0	f	1665284058	0	0	50	1	1	43	\N	\N	\N	\N
2116	消防远端03-4#	远端机	online	0	6H外侧	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2071	SN202110521080010029	2f359de25e2346f6aae43d1ff45cadc1	192.168.1.35	\N	33	6H外侧	0	0	f	1665284054	0	0	50	1	1	44	\N	\N	\N	\N
2117	消防远端04-1#	远端机	online	0	7H内侧	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2072	SN202110521080010030	de70011083b349288026d03471e93c5c	192.168.1.36	\N	34	7H内侧	0	0	f	1665284054	0	0	50	1	1	45	\N	\N	\N	\N
2118	消防远端04-2#	远端机	online	0	7H外侧	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2072	SN202110521080010031	7cd7eaf0c9054850b5ed11aef650d2a8	192.168.1.37	\N	35	7H外侧	0	0	f	1665284053	0	0	50	1	1	46	\N	\N	\N	\N
2119	消防远端04-3#	远端机	online	0	8H内侧	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2072	SN202110521080010032	5ad8c3dc3daf4d45aaa56bc5c8275116	192.168.1.38	\N	36	8H内侧	0	0	f	1665284051	0	0	50	1	1	47	\N	\N	\N	\N
2120	消防远端04-4#	远端机	online	0	8H外侧	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2072	SN202110521080010033	fd1f35e438a34b1ea023b744f246571e	192.168.1.39	\N	37	8H外侧	0	0	f	1665284051	0	0	50	1	1	48	\N	\N	\N	\N
2121	消防远端05-1#	远端机	online	0	N	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2073	SN202110521080010034	0e4a71fede5b4b6eb629a7c10c883f2a	192.168.1.40	\N	38	N	0	0	f	1665284051	0	0	50	1	1	\N	\N	\N	\N	\N
2122	消防远端05-2#	远端机	online	0	W	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2073	SN202110521080010035	55c49479ae594fe1b5cce93a318ffc5f	192.168.1.41	\N	39	W	0	0	f	1665284050	0	0	50	1	1	\N	\N	\N	\N	\N
2123	消防远端05-3#	远端机	online	0	E	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2073	SN202110521080010036	626107c8313a4650b1497a42f2438519	192.168.1.42	\N	40	E	0	0	f	1665284050	0	0	50	1	1	\N	\N	\N	\N	\N
2124	消防远端05-4#	远端机	online	0	G1	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2073	SN202110521080010037	e23ac130f1a74a7caca16c097ddf054f	192.162.1.43	\N	41	G1	0	0	f	1665284052	0	0	50	1	1	52	\N	\N	\N	\N
2125	消防远端06-1#	远端机	online	0	G3	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2074	SN202110521080010038	5e208fb66fe14a3b98a23fc2f28de31d	192.168.1.45	\N	43	G3	0	0	f	1665284049	0	0	50	1	1	53	\N	\N	\N	\N
2126	消防远端06-2#	远端机	online	0	E1b	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2074	SN202110521080010039	ec87317ed6994182ab5e8642225a52f6	192.168.1.46	\N	44	E1b	0	0	f	1665284049	0	0	50	1	1	54	\N	\N	\N	\N
2127	消防远端06-3#	远端机	online	0	E1C	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2074	SN202110521080010040	b71c7be0c3c64dd09adddfc9e151a382	192.168.1.47	\N	45	E1C	0	0	f	1665284048	0	0	50	1	1	\N	\N	\N	\N	\N
2128	消防远端06-4#	远端机	online	0	E1d	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2074	SN202110521080010041	30675e2d71dd4d3cac00907d0e20a9fd	192.168.1.48	\N	46	E1d	0	0	f	1665284048	0	0	50	1	1	\N	\N	\N	\N	\N
2129	消防远端07-1#	远端机	online	0	E2c	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2075	SN202110521080010042	092f59f4b9094def9d56aed88cb61c74	192.168.1.51	\N	49	E2c	0	0	f	1665284045	0	0	50	1	1	\N	\N	\N	\N	\N
2130	消防远端07-2#	远端机	online	0	E2d	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2075	SN202110521080010043	25fa83c3f0b146fc9b617e1bf603dede	192.168.1.52	\N	50	E2d	0	0	f	1665284045	0	0	50	1	1	\N	\N	\N	\N	\N
2131	消防远端08-1#	远端机	online	0	Ao馆左侧	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2076	SN202110521080010044	97a569382008455e920de5629c5fc672	192.168.1.53	\N	51	Ao馆左侧	0	0	f	1665284044	0	0	50	1	1	\N	\N	\N	\N	\N
2132	消防远端08-2#	远端机	online	0	AO馆中侧	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2076	SN202110521080010045	04b10fe2889f426a8d8bf3c7d144afbc	192.168.1.54	\N	52	AO馆中侧	0	0	f	1665284044	0	0	50	1	1	\N	\N	\N	\N	\N
2133	消防远端08-3#	远端机	online	0	BO馆中侧	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2076	SN202110521080010046	075562dd739b40279d551eb5211b522b	192.168.1.55	\N	53	BO馆中侧	0	0	f	1665284043	0	0	50	1	1	\N	\N	\N	\N	\N
2134	消防远端08-4#	远端机	online	0	AO馆右侧	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2076	SN202110521080010047	74262843c05944cbb6cc1ae913d529b1	192.168.1.56	\N	54	AO馆右侧	0	0	f	1665284043	0	0	50	1	1	\N	\N	\N	\N	\N
2137	消防远端09-1#	远端机	online	0	BO馆左侧	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	1901	SN202110521080010050	e51c8d8d12164b5394a1409c9ee0ccd8	192.168.1.59	\N	57	BO馆左侧	0	0	f	1665284042	0	0	50	1	1	\N	\N	\N	\N	\N
2138	消防远端09-2#	远端机	online	0	CO馆左侧	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	1901	SN202110521080010051	f106dcb76e724a3fb68c3bbeeed5b7d0	192.168.1.60	\N	58	CO馆左侧	0	0	f	1665284041	0	0	50	1	1	\N	\N	\N	\N	\N
2139	消防远端09-3#	远端机	online	0	CO馆中侧	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	1901	SN202110521080010052	5fd6899dbe0c43ffadde84e0d5fd3dd8	192.168.1.61	\N	59	CO馆中侧	0	0	f	1665284040	0	0	50	1	1	\N	\N	\N	\N	\N
2140	消防远端09-4#	远端机	online	0	CO馆右侧	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	1901	SN202110521080010053	cba60c9ff9664457bf84060be27d1544	192.168.1.62	\N	60	CO馆右侧	0	0	f	1665284039	0	0	50	1	1	\N	\N	\N	\N	\N
2141	消防远端07-3#	远端机	online	0	G2	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2075	SN202110521080010054	e095c2dc37a74a79bb22b763eb61ab9e	192.168.1.144	\N	61	G2	0	0	f	1665284038	0	0	50	1	1	\N	\N	\N	\N	\N
2142	消防远端07-4#	远端机	online	0	E2a	\N	\N	\N	\N	\N	\N	63	2022-10-09 02:46:46	2024-05-28 22:00:03	\N	2075	SN202110521080010055	d6670c9b0d084d7481bbf17835f4c7c8	192.168.1.142	\N	62	E2a	0	0	f	1665284038	0	0	50	1	1	\N	\N	\N	\N	\N
2254	调度主站001#	信道机	online	0	消防控制室总机房 4#机柜	\N	\N	\N	\N	\N	\N	1	2022-10-09 03:46:59	2024-05-28 22:00:03	\N	\N	AZR10QBGANQ1AN10	485b792b65114992866a252707886c11	192.168.1.176	\N	174	消防控制室总机房 4#机柜	0	0	f	1665287428	0	0	50	2	4	\N	\N	\N	\N	\N
2255	消防近端01# 	近端机	online	0	隧道管理中心2F机房无线机柜	\N	\N	\N	\N	\N	\N	10	2022-10-09 03:46:59	2024-05-28 22:00:03	\N	\N	SN202110521080010151	a4cc41911afd4831a449f198e963b5d7	192.168.1.177	\N	175	隧道管理中心2F机房无线机柜	0	0	f	1665287427	0	0	50	2	4	66	\N	\N	\N	\N
10047	对讲机-987	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:50:36	2022-04-07 01:50:36	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	987	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
2256	消防近端02#	近端机	online	0	隧道管理中心2F机房无线机柜	\N	\N	\N	\N	\N	\N	10	2022-10-09 03:46:59	2024-05-28 22:00:03	\N	\N	SN202110521080010152	a552c3fece2944cfb504140a1fe031bd	192.168.1.178	\N	176	隧道管理中心2F机房无线机柜	0	0	f	1665287427	0	0	50	2	4	66	\N	\N	\N	\N
2257	消防近端03#	近端机	online	0	隧道管理中心2F机房无线机柜	\N	\N	\N	\N	\N	\N	10	2022-10-09 03:46:59	2024-05-28 22:00:03	\N	\N	SN202110521080010153	0d44d698b3ae4656b6c9b5f50893e2ec	192.168.1.179	\N	177	隧道管理中心2F机房无线机柜	0	0	f	1665287426	0	0	50	2	4	66	\N	\N	\N	\N
2258	消防近端04#	近端机	online	0	隧道管理中心2F机房无线机柜	\N	\N	\N	\N	\N	\N	10	2022-10-09 03:46:59	2024-05-28 22:00:03	\N	\N	SN202110521080010154	216a4a69bed4440d85eee011e24841dc	192.168.1.180	\N	178	隧道管理中心2F机房无线机柜	0	0	f	1665287426	0	0	50	2	4	66	\N	\N	\N	\N
2259	消防近端05#	近端机	online	0	隧道管理中心2F机房无线机柜	\N	\N	\N	\N	\N	\N	10	2022-10-09 03:46:59	2024-05-28 22:00:03	\N	\N	SN202110521080010155	655ae16137584b8e9c45d1e1f358d7b4	192.168.1.181	\N	179	隧道管理中心2F机房无线机柜	0	0	f	1665287426	0	0	50	2	4	66	\N	\N	\N	\N
2260	消防近端06#	近端机	online	0	隧道管理中心2F机房无线机柜	\N	\N	\N	\N	\N	\N	10	2022-10-09 03:46:59	2024-05-28 22:00:03	\N	\N	SN202110521080010156	b37caf33483a48cca3cec6099fb50381	192.168.1.182	\N	180	隧道管理中心2F机房无线机柜	0	0	f	1665287425	0	0	50	2	4	66	\N	\N	\N	\N
2261	消防近端07#	近端机	online	0	浦东工作井B1F弱电机房	\N	\N	\N	\N	\N	\N	10	2022-10-09 03:46:59	2024-05-28 22:00:03	\N	\N	SN202110521080010181	81fe51c59a6840efa9cb501822ad6b47	192.168.1.207	\N	205	浦东工作井B1F弱电机房	0	0	f	1665287425	0	0	50	2	4	66	\N	\N	\N	\N
2262	消防近端08#	近端机	online	0	浦东工作井B1F弱电机房	\N	\N	\N	\N	\N	\N	10	2022-10-09 03:46:59	2024-05-28 22:00:03	\N	\N	SN202110521080010182	fec5cce679974f6d92519928aa21d470	192.168.1.208	\N	206	浦东工作井B1F弱电机房	0	0	f	1665287424	0	0	50	2	4	66	\N	\N	\N	\N
2265	消防远端01-1#	远端机	online	0	浦东工作井B1F弱电机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 03:46:59	2024-05-28 22:00:03	\N	2255	SN202110521080010157	ef33e35823b844868d48f3d2e8d6b9de	192.168.1.183	\N	181	浦东工作井B1F弱电机房	0	0	f	1665287459	0	0	50	2	4	67	\N	\N	\N	\N
2266	消防远端01-2#	远端机	online	0	浦东工作井B1F弱电机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 03:46:59	2024-05-28 22:00:03	\N	2255	SN202110521080010158	6f80d31531d344dd82f26f70f0dd2a51	192.168.1.184	\N	182	浦东工作井B1F弱电机房	0	0	f	1665287465	0	0	50	2	4	68	\N	\N	\N	\N
2267	消防远端01-3#	远端机	online	0	浦东工作井B1F弱电机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 03:46:59	2024-05-28 22:00:03	\N	2255	SN202110521080010159	7a48ed8ec3614369be7bde6480624eaa	192.168.1.185	\N	183	浦东工作井B1F弱电机房	0	0	f	1665287458	0	0	50	2	4	\N	\N	\N	\N	\N
2268	消防远端01-4#	远端机	online	0	浦东工作井B1F弱电机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 03:46:59	2024-05-28 22:00:03	\N	2255	SN202110521080010160	231fc6f4bd034e7487d8e0d6ccc91c7c	192.168.1.186	\N	184	浦东工作井B1F弱电机房	0	0	f	1665287457	0	0	50	2	4	\N	\N	\N	\N	\N
2269	消防远端02-1#	远端机	online	0	浦东工作井B1F弱电机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 03:46:59	2024-05-28 22:00:03	\N	2256	SN202110521080010161	c4c16e99788e4f9cab51bd40331a9cad	192.168.1.187	\N	185	浦东工作井B1F弱电机房	0	0	f	1665287466	0	0	50	2	4	\N	\N	\N	\N	\N
2270	消防远端02-2#	远端机	online	0	浦东工作井B1F弱电机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 03:46:59	2024-05-28 22:00:03	\N	2256	SN202110521080010162	2e0b4a2394af4bb28455cc1939c70201	192.168.1.188	\N	186	浦东工作井B1F弱电机房	0	0	f	1665287456	0	0	50	2	4	\N	\N	\N	\N	\N
2271	消防远端02-3#	远端机	online	0	浦东工作井B1F弱电机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 03:46:59	2024-05-28 22:00:03	\N	2256	SN202110521080010163	22d1c3d60ee34994bfb1b94f00505fa8	192.168.1.189	\N	187	浦东工作井B1F弱电机房	0	0	f	1665287456	0	0	50	2	4	\N	\N	\N	\N	\N
2272	消防远端02-4#	远端机	online	0	浦东工作井B1F弱电机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 03:46:59	2024-05-28 22:00:03	\N	2256	SN202110521080010164	109450a0fa194438ab5b6358554ba98a	192.168.1.190	\N	188	浦东工作井B1F弱电机房	0	0	f	1665287455	0	0	50	2	4	\N	\N	\N	\N	\N
2273	消防远端03-1#	远端机	online	0	浦东工作井B1F弱电机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 03:46:59	2024-05-28 22:00:03	\N	2257	SN202110521080010165	0715ae0e625c4e79acaeab0d2f443d58	192.168.1.191	\N	189	浦东工作井B1F弱电机房	0	0	f	1665287455	0	0	50	2	4	\N	\N	\N	\N	\N
2274	消防远端03-2#	远端机	online	0	浦东工作井B1F弱电机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 03:46:59	2024-05-28 22:00:03	\N	2257	SN202110521080010166	8cbad9cd1ad54678b93ae4a5c59e05c3	192.168.1.192	\N	190	浦东工作井B1F弱电机房	0	0	f	1665287473	0	0	50	2	4	\N	\N	\N	\N	\N
2275	消防远端03-3#	远端机	online	0	浦东工作井B1F弱电机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 03:46:59	2024-05-28 22:00:03	\N	2257	SN202110521080010167	e43c86bafe8d4758a25832ed112e5129	192.168.1.193	\N	191	浦东工作井B1F弱电机房	0	0	f	1665287472	0	0	50	2	4	\N	\N	\N	\N	\N
2276	消防远端03-4#	远端机	online	0	浦东工作井B1F弱电机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 03:46:59	2024-05-28 22:00:03	\N	2257	SN202110521080010168	a8b994729e234ab2894ee164526d9c81	192.168.1.194	\N	192	浦东工作井B1F弱电机房	0	0	f	1665287472	0	0	50	2	4	\N	\N	\N	\N	\N
2277	消防远端04-1#	远端机	online	0	浦东工作井B1F弱电机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 03:46:59	2024-05-28 22:00:03	\N	2258	SN202110521080010169	ac3733e658b6464bac6f2376ba88c8c9	192.168.1.195	\N	193	浦东工作井B1F弱电机房	0	0	f	1665287472	0	0	50	2	4	\N	\N	\N	\N	\N
2278	消防远端04-2#	远端机	online	0	浦东工作井B1F弱电机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 03:46:59	2024-05-28 22:00:03	\N	2258	SN202110521080010170	baf92554765448ac8684a7c1d8d8c80b	192.168.1.196	\N	194	浦东工作井B1F弱电机房	0	0	f	1665287471	0	0	50	2	4	\N	\N	\N	\N	\N
2279	消防远端04-3#	远端机	online	0	浦东工作井B1F弱电机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 03:46:59	2024-05-28 22:00:03	\N	2258	SN202110521080010171	0fd62dfe73c041138ad0aeaed98db20c	192.168.1.197	\N	195	浦东工作井B1F弱电机房	0	0	f	1665287471	0	0	50	2	4	\N	\N	\N	\N	\N
2280	消防远端04-4#	远端机	online	0	浦东工作井B1F弱电机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 03:46:59	2024-05-28 22:00:03	\N	2258	SN202110521080010172	bc5c08fb333e48c4bec9202940b2696b	192.168.1.198	\N	196	浦东工作井B1F弱电机房	0	0	f	1665287471	0	0	50	2	4	\N	\N	\N	\N	\N
2281	消防远端05-1#	远端机	online	0	浦东工作井B1F弱电机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 03:46:59	2024-05-28 22:00:03	\N	2259	SN202110521080010173	f0495973074e4e129aaf2141c9fa2e2d	192.168.1.199	\N	197	浦东工作井B1F弱电机房	0	0	f	1665287470	0	0	50	2	4	\N	\N	\N	\N	\N
2282	消防远端05-2#	远端机	online	0	浦东工作井B1F弱电机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 03:46:59	2024-05-28 22:00:03	\N	2259	SN202110521080010174	9098de6e94d34bfc81d669a4ee9a2403	192.168.1.200	\N	198	浦东工作井B1F弱电机房	0	0	f	1665287469	0	0	50	2	4	\N	\N	\N	\N	\N
2283	消防远端05-3#	远端机	online	0	浦东工作井B1F弱电机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 03:46:59	2024-05-28 22:00:03	\N	2259	SN202110521080010175	f533505e3097478c9687e7e2015f522e	192.168.1.201	\N	199	浦东工作井B1F弱电机房	0	0	f	1665287469	0	0	50	2	4	\N	\N	\N	\N	\N
2284	消防远端05-4#	远端机	online	0	浦东工作井B1F弱电机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 03:46:59	2024-05-28 22:00:03	\N	2259	SN202110521080010176	0970f97262dd4805a39b7d5e2ce7951f	192.168.1.202	\N	200	浦东工作井B1F弱电机房	0	0	f	1665287478	0	0	50	2	4	\N	\N	\N	\N	\N
2285	消防远端06-1#	远端机	online	0	浦东工作井B1F弱电机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 03:46:59	2024-05-28 22:00:03	\N	2260	SN202110521080010177	83fec337ce2e4b29819e961fa3661c51	192.168.1.203	\N	201	浦东工作井B1F弱电机房	0	0	f	1665287478	0	0	50	2	4	\N	\N	\N	\N	\N
2286	消防远端06-2#	远端机	online	0	浦东工作井B1F弱电机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 03:46:59	2024-05-28 22:00:03	\N	2260	SN202110521080010178	b011e672c203427ca061be975ebb20b2	192.168.1.204	\N	202	浦东工作井B1F弱电机房	0	0	f	1665287478	0	0	50	2	4	\N	\N	\N	\N	\N
10048	对讲机-988	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:50:36	2022-04-07 01:50:36	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	988	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
2287	消防远端06-3#	远端机	online	0	浦东工作井B1F弱电机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 03:46:59	2024-05-28 22:00:03	\N	2260	SN202110521080010179	5815a3d39fbf482ca5f46db154e7cc69	192.168.1.205	\N	203	浦东工作井B1F弱电机房	0	0	f	1665287477	0	0	50	2	4	\N	\N	\N	\N	\N
2288	消防远端06-4#	远端机	online	0	浦东工作井B1F弱电机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 03:46:59	2024-05-28 22:00:03	\N	2260	SN202110521080010180	1e9c8d07f345426bbcbf1e5498c52a8c	192.168.1.206	\N	204	浦东工作井B1F弱电机房	0	0	f	1665287477	0	0	50	2	4	\N	\N	\N	\N	\N
2289	消防远端07-1#	远端机	online	0	浦东工作井B1F弱电机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 03:46:59	2024-05-28 22:00:03	\N	2261	SN202110521080010183	3652907a15fc42dd815c0781667db8e0	192.168.1.209	\N	207	浦东工作井B1F弱电机房	0	0	f	1665287476	0	0	50	2	4	\N	\N	\N	\N	\N
2290	消防远端07-2#	远端机	online	0	浦东工作井B1F弱电机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 03:46:59	2024-05-28 22:00:03	\N	2261	SN202110521080010184	b2115fb738ec47f7808245420232172a	192.168.1.210	\N	208	浦东工作井B1F弱电机房	0	0	f	1665287476	0	0	50	2	4	\N	\N	\N	\N	\N
2291	消防远端07-3#	远端机	online	0	浦东工作井B1F弱电机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 03:46:59	2024-05-28 22:00:03	\N	2261	SN202110521080010185	71c9cf933ece4eb49c946e8a0114bb2f	192.168.1.211	\N	209	浦东工作井B1F弱电机房	0	0	f	1665287475	0	0	50	2	4	\N	\N	\N	\N	\N
2292	消防远端07-4#	远端机	online	0	浦东工作井B1F弱电机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 03:46:59	2024-05-28 22:00:03	\N	2261	SN202110521080010186	73c0e6341cdf4f0b839a2d07a5a2b272	192.168.1.212	\N	210	浦东工作井B1F弱电机房	0	0	f	1665287475	0	0	50	2	4	\N	\N	\N	\N	\N
2293	消防远端08-1#	远端机	online	0	浦东工作井B1F弱电机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 03:46:59	2024-05-28 22:00:03	\N	2262	SN202110521080010187	c59dcff2be81461681538ca49feca779	192.168.1.213	\N	211	浦东工作井B1F弱电机房	0	0	f	1665287475	0	0	50	2	4	\N	\N	\N	\N	\N
2294	消防远端08-2#	远端机	online	0	浦东工作井B1F弱电机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 03:46:59	2024-05-28 22:00:03	\N	2262	SN202110521080010188	36863815ab7845ab9e10841493739caf	192.168.1.214	\N	212	浦东工作井B1F弱电机房	0	0	f	1665287482	0	0	50	2	4	\N	\N	\N	\N	\N
2295	消防远端08-3#	远端机	online	0	浦东工作井B1F弱电机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 03:46:59	2024-05-28 22:00:03	\N	2262	SN202110521080010189	2c59b1ad911d41b79298d90f5233dc21	192.168.1.215	\N	213	浦东工作井B1F弱电机房	0	0	f	1665287482	0	0	50	2	4	\N	\N	\N	\N	\N
2296	消防远端08-4#	远端机	online	0	浦东工作井B1F弱电机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 03:46:59	2024-05-28 22:00:03	\N	2262	SN202110521080010190	b4e783896a4c44bc863e1baa6e242877	192.168.1.216	\N	214	浦东工作井B1F弱电机房	0	0	f	1665287481	0	0	50	2	4	\N	\N	\N	\N	\N
2327	酒店远端04-1#	远端机	online	0	酒店20F 西侧弱电井#A254	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:16:01	2024-05-28 22:00:03	\N	2566	SN202110521080010138	007ecfce20f84acb9c93b6106907db87	192.168.1.163	\N	161	酒店20F 西侧弱电井#A254	0	0	f	1665292893	0	0	50	3	5	70	\N	\N	\N	\N
2399	消防近端03#	近端机	online	0	消防近端08#	\N	\N	\N	\N	\N	\N	10	2022-10-09 05:37:13	2024-05-28 22:00:03	\N	\N	SN202110521080010091	35213a6dcb504ac5bf204f115efdaf46	192.168.1.112	\N	112	消防近端08#	0	0	f	1667296079	0	0	50	5	10	147	\N	\N	\N	\N
2423	消防远端03-1#	远端机	online	0	办公楼D座5F CD530弱电井	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:37:13	2024-05-28 22:00:03	\N	2399	SN202110521080010115	b9bc8bb9781b4830a34455867c21f0db	192.168.1.136	\N	136	办公楼D座5F CD530弱电井	0	0	f	1666937466	0	0	50	5	10	\N	\N	\N	\N	\N
2561	酒店主站001#	信道机	online	0	酒店消防控制中心B2F 4#机柜	\N	\N	\N	\N	\N	\N	1	2022-10-09 05:16:01	2024-05-28 22:00:03	\N	\N	AZR10QBGANQ1AN08	e158a37294a34d499d4ad69b7def04f3	192.168.1.137	\N	137	酒店消防控制中心B2F 4#机柜	0	0	f	1665292880	0	0	50	3	5	\N	\N	\N	\N	\N
2562	酒店从站002#	信道机	online	0	酒店消防控制中心B2F 4#机柜	\N	\N	\N	\N	\N	\N	1	2022-10-09 05:16:01	2024-05-28 22:00:03	\N	\N	AZR10QBGANQ1AN09	de4dc5ad6b4d460790916cee3f77b3a6	192.168.1.138	\N	138	酒店消防控制中心B2F 4#机柜	0	0	f	1665292878	0	0	50	3	5	\N	\N	\N	\N	\N
2563	酒店近端01#	近端机	online	0	酒店消防控制中心B2F 4#机柜	\N	\N	\N	\N	\N	\N	10	2022-10-09 05:16:01	2024-05-28 22:00:03	\N	\N	SN202110521080010116	42f07448445a455dad6e26af86405666	192.168.1.139	\N	139	酒店消防控制中心B2F 4#机柜	0	0	f	1665292879	0	0	50	3	5	\N	\N	\N	\N	\N
2564	酒店近端02#	近端机	online	0	酒店消防控制中心B2F 4#机柜	\N	\N	\N	\N	\N	\N	10	2022-10-09 05:16:01	2024-05-28 22:00:03	\N	\N	SN202110521080010117	470111f461384a899f98e5dcf9db506b	192.168.1.140	\N	140	酒店消防控制中心B2F 4#机柜	0	0	f	1665292878	0	0	50	3	5	\N	\N	\N	\N	\N
2565	酒店近端03#	近端机	online	0	酒店消防控制中心B2F 4#机柜	\N	\N	\N	\N	\N	\N	10	2022-10-09 05:16:01	2024-05-28 22:00:03	\N	\N	SN202110521080010118	539598c58cf942e1ae05e802045e320c	192.168.1.141	\N	141	酒店消防控制中心B2F 4#机柜	0	0	f	1665292877	0	0	50	3	5	\N	\N	\N	\N	\N
2566	酒店近端04#	近端机	online	0	酒店消防控制中心B2F 4#机柜	\N	\N	\N	\N	\N	\N	10	2022-10-09 05:16:01	2024-05-28 22:00:03	\N	\N	SN202110521080010119	33db066719af4f6d82c6c83afb6ca26e	192.168.1.143	\N	142	酒店消防控制中心B2F 4#机柜	0	0	f	1665292877	0	0	50	3	5	\N	\N	\N	\N	\N
2567	酒店近端05#	近端机	online	0	酒店消防控制中心B2F 4#机柜	\N	\N	\N	\N	\N	\N	10	2022-10-09 05:16:01	2024-05-28 22:00:03	\N	\N	SN202110521080010120	207841c2d8e245b289a5cd81d0e9bec0	192.168.1.145	\N	143	酒店消防控制中心B2F 4#机柜	0	0	f	1665292876	0	0	50	3	5	\N	\N	\N	\N	\N
2568	酒店近端06#	近端机	online	0	酒店消防控制中心B2F 4#机柜	\N	\N	\N	\N	\N	\N	10	2022-10-09 05:16:01	2024-05-28 22:00:03	\N	\N	SN202110521080010121	45b0e9702a294f19a4a8e8dae2be24f3	192.168.1.146	\N	144	酒店消防控制中心B2F 4#机柜	0	0	f	1665292876	0	0	50	3	5	\N	\N	\N	\N	\N
2569	酒店近端07#	近端机	online	0	酒店消防控制中心B2F 4#机柜	\N	\N	\N	\N	\N	\N	10	2022-10-09 05:16:01	2024-05-28 22:00:03	\N	\N	SN202110521080010122	91b1d14ebae14e148a101ae2f55c4197	192.168.1.147	\N	145	酒店消防控制中心B2F 4#机柜	0	0	f	1665292875	0	0	50	3	5	\N	\N	\N	\N	\N
2570	酒店远端01-1#	远端机	online	0	酒店B1F 西侧弱电机房 #194	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:16:01	2024-05-28 22:00:03	\N	2563	SN202110521080010123	94d780643874480fa9b6ff2cd2a42e1c	192.168.1.148	\N	146	酒店B1F 西侧弱电机房 #194	0	0	f	1665292881	0	0	50	3	5	\N	\N	\N	\N	\N
2571	酒店远端01-2#	远端机	online	0	酒店B1F 东侧弱电机房 #122	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:16:01	2024-05-28 22:00:03	\N	2563	SN202110521080010124	9aa5fee803f045c28cf3214695fba91b	192.168.1.149	\N	147	酒店B1F 东侧弱电机房 #122	0	0	f	1665292886	0	0	50	3	5	71	\N	\N	\N	\N
2572	酒店远端01-3#	远端机	online	0	酒店1F 南侧弱电机房 #012	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:16:01	2024-05-28 22:00:03	\N	2563	SN202110521080010125	ec9954bd68954bea8c8ff7215a02d406	192.168.1.150	\N	148	酒店1F 南侧弱电机房 #012	0	0	f	1665292885	0	0	50	3	5	72	\N	\N	\N	\N
2573	酒店远端01-4#	远端机	online	0	酒店1F 北侧弱电机房 #023	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:16:01	2024-05-28 22:00:03	\N	2563	SN202110521080010126	693817567f3647cbaa1c297a5e6665c9	192.168.1.151	\N	149	酒店1F 北侧弱电机房 #023	0	0	f	1665292885	0	0	50	3	5	73	\N	\N	\N	\N
2574	酒店远端02-1#	远端机	online	0	酒店5F 西侧弱电井#A051	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:16:01	2024-05-28 22:00:03	\N	2564	SN202110521080010127	604625e5bf0a4e55bb1f42240a48404d	192.168.1.152	\N	150	酒店5F 西侧弱电井#A051	0	0	f	1665292884	0	0	50	3	5	74	\N	\N	\N	\N
2575	酒店远端02-2#	远端机	online	0	酒店10F 西侧弱电井#A101	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:16:01	2024-05-28 22:00:03	\N	2564	SN202110521080010128	a627d8c24ed3452590a77c52bdaf6bb5	192.168.1.153	\N	151	酒店10F 西侧弱电井#A101	0	0	f	1665292887	0	0	50	3	5	75	\N	\N	\N	\N
2576	酒店远端02-3#	远端机	online	0	酒店15F 西侧弱电井#A151	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:16:01	2024-05-28 22:00:03	\N	2564	SN202110521080010129	6210b89eabc840449d2fed92dc0007c9	192.168.1.154	\N	152	酒店15F 西侧弱电井#A151	0	0	f	1665292883	0	0	50	3	5	\N	\N	\N	\N	\N
2577	酒店远端02-4#	远端机	online	0	酒店20F 西侧弱电井#A201	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:16:01	2024-05-28 22:00:03	\N	2564	SN202110521080010130	5f90e7abea524614b434b81903170e1f	192.168.1.155	\N	153	酒店20F 西侧弱电井#A201	0	0	f	1665292888	0	0	50	3	5	\N	\N	\N	\N	\N
2578	酒店远端03-1#	远端机	online	0	酒店20F 西侧弱电井#A209	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:16:01	2024-05-28 22:00:03	\N	2565	SN202110521080010131	a67a7698f23a4acdbcb7f072b460bc67	192.168.1.156	\N	154	酒店20F 西侧弱电井#A209	0	0	f	1665292883	0	0	50	3	5	\N	\N	\N	\N	\N
2579	酒店远端03-2#	远端机	online	0	酒店20F 西侧弱电井#A209	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:16:01	2024-05-28 22:00:03	\N	2565	SN202110521080010132	6eb8a21631004e5c9575fcaa1b631533	192.168.1.157	\N	155	酒店20F 西侧弱电井#A209	0	0	f	1665292882	0	0	50	3	5	\N	\N	\N	\N	\N
2580	酒店远端03-3#	远端机	online	0	酒店20F 西侧弱电井#A209	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:16:01	2024-05-28 22:00:03	\N	2565	SN202110521080010133	64a03ea5e6ce4873bd67379c06e28aa1	192.168.1.158	\N	156	酒店20F 西侧弱电井#A209	0	0	f	1665292882	0	0	50	3	5	\N	\N	\N	\N	\N
2581	酒店远端03-4#	远端机	online	0	酒店20F 西侧弱电井#A209	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:16:01	2024-05-28 22:00:03	\N	2565	SN202110521080010134	776abb2f38054ae9984fb457b41c6151	192.168.1.159	\N	157	酒店20F 西侧弱电井#A209	0	0	f	1665292895	0	0	50	3	5	\N	\N	\N	\N	\N
2582	酒店远端04-2#	远端机	online	0	酒店20F 西侧弱电井#A254	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:16:01	2024-05-28 22:00:03	\N	2566	SN202110521080010135	f4da02092f714940bad2e4e1c7213e72	192.168.1.160	\N	158	酒店20F 西侧弱电井#A254	0	0	f	1665292894	0	0	50	3	5	\N	\N	\N	\N	\N
2583	酒店远端04-3#	远端机	online	0	酒店20F 西侧弱电井#A254	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:16:01	2024-05-28 22:00:03	\N	2566	SN202110521080010136	de63fc0c6a464c6a9efbf923c4f81714	192.168.1.161	\N	159	酒店20F 西侧弱电井#A254	0	0	f	1665292894	0	0	50	3	5	\N	\N	\N	\N	\N
2584	酒店远端04-4#	远端机	online	0	酒店20F 西侧弱电井#A254	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:16:01	2024-05-28 22:00:03	\N	2566	SN202110521080010137	a7a27d9fb1cc4277b417a6f8dc00fc12	192.168.1.162	\N	160	酒店20F 西侧弱电井#A254	0	0	f	1665292893	0	0	50	3	5	\N	\N	\N	\N	\N
2585	酒店远端05-1#	远端机	online	0	酒店20F 西侧弱电井#A406	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:16:01	2024-05-28 22:00:03	\N	2567	SN202110521080010139	b90a06c228d04fab99fd87bfd7c1d33e	192.168.1.164	\N	162	酒店20F 西侧弱电井#A406	0	0	f	1665292892	0	0	50	3	5	\N	\N	\N	\N	\N
2586	酒店远端05-2#	远端机	online	0	酒店20F 西侧弱电井#A406	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:16:01	2024-05-28 22:00:03	\N	2567	SN202110521080010140	d8cb3b70f946435fb97216dc38f102c3	192.168.1.165	\N	163	酒店20F 西侧弱电井#A406	0	0	f	1665292892	0	0	50	3	5	\N	\N	\N	\N	\N
2587	酒店远端05-3#	远端机	online	0	酒店20F 西侧弱电井#A406	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:16:01	2024-05-28 22:00:03	\N	2567	SN202110521080010141	a53fa7d5e3384b7caeb4047b06a64f42	192.168.1.166	\N	164	酒店20F 西侧弱电井#A406	0	0	f	1665292896	0	0	50	3	5	\N	\N	\N	\N	\N
2588	酒店远端05-4#	远端机	online	0	酒店20F 西侧弱电井#A406	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:16:01	2024-05-28 22:00:03	\N	2567	SN202110521080010142	582cdbd639e54072ae577b1d486cebf6	192.168.1.167	\N	165	酒店20F 西侧弱电井#A406	0	0	f	1665292891	0	0	50	3	5	\N	\N	\N	\N	\N
2589	酒店远端06-1#	远端机	online	0	酒店20F 西侧弱电井#A305	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:16:01	2024-05-28 22:00:03	\N	2568	SN202110521080010143	3619e600fe884764977133bd1160e67a	192.168.1.168	\N	166	酒店20F 西侧弱电井#A305	0	0	f	1665292897	0	0	50	3	5	\N	\N	\N	\N	\N
2590	酒店远端06-2#	远端机	online	0	酒店20F 西侧弱电井#A305	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:16:01	2024-05-28 22:00:03	\N	2568	SN202110521080010144	7ac1b82f9bce4dd99c54574a31ef2797	192.168.1.169	\N	167	酒店20F 西侧弱电井#A305	0	0	f	1665292901	0	0	50	3	5	\N	\N	\N	\N	\N
2591	酒店远端06-3#	远端机	online	0	酒店20F 西侧弱电井#A305	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:16:01	2024-05-28 22:00:03	\N	2568	SN202110521080010145	e86de9fb0a954e5abd16b68b2ffe478c	192.168.1.170	\N	168	酒店20F 西侧弱电井#A305	0	0	f	1665292901	0	0	50	3	5	\N	\N	\N	\N	\N
2592	酒店远端06-4#	远端机	online	0	酒店20F 西侧弱电井#A305	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:16:01	2024-05-28 22:00:03	\N	2568	SN202110521080010146	e713a085db5f40299690fca3d60a08bf	192.168.1.171	\N	169	酒店20F 西侧弱电井#A305	0	0	f	1665292903	0	0	50	3	5	\N	\N	\N	\N	\N
2593	酒店远端07-1#	远端机	online	0	酒店20F 西侧弱电井#A305	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:16:01	2024-05-28 22:00:03	\N	2569	SN202110521080010147	99329c637a134e3fa95bf72ae19f0822	192.168.1.172	\N	170	酒店20F 西侧弱电井#A305	0	0	f	1665292900	0	0	50	3	5	\N	\N	\N	\N	\N
2594	酒店远端07-2#	远端机	online	0	酒店20F 西侧弱电井#A305	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:16:01	2024-05-28 22:00:03	\N	2569	SN202110521080010148	d2dd2f9cadea4b13967ca7f71bf4e65b	192.168.1.173	\N	171	酒店20F 西侧弱电井#A305	0	0	f	1665292899	0	0	50	3	5	\N	\N	\N	\N	\N
2595	酒店远端07-3#	远端机	online	0	酒店20F 西侧弱电井#A305	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:16:01	2024-05-28 22:00:03	\N	2569	SN202110521080010149	e2e18fe81aa947efa765b178c58616c1	192.168.1.174	\N	172	酒店20F 西侧弱电井#A305	0	0	f	1665292899	0	0	50	3	5	\N	\N	\N	\N	\N
2596	酒店远端07-4#	远端机	online	0	酒店20F 西侧弱电井#A305	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:16:01	2024-05-28 22:00:03	\N	2569	SN202110521080010150	ea8b6490ca094513aef315118bbf7241	192.168.1.175	\N	173	酒店20F 西侧弱电井#A305	0	0	f	1665292898	0	0	50	3	5	\N	\N	\N	\N	\N
2598	近端01#	近端机	online	0	消防控制室总机房 4#机柜	\N	\N	\N	\N	\N	\N	10	2022-10-09 05:37:13	2024-05-28 22:00:03	\N	\N	SN202110521080010091	597e4935057d48f9a46b1825cd8c2f82	192.168.1.107	\N	107	消防控制室总机房 4#机柜	0	0	f	1665294043	0	0	50	5	9	146	\N	\N	\N	\N
2599	近端02#	近端机	online	0	消防控制室总机房 4#机柜	\N	\N	\N	\N	\N	\N	10	2022-10-09 05:37:13	2024-05-28 22:00:03	\N	\N	SN202110521080010092	696d053d5bbe4f0f92928ecbf9950412	192.168.1.108	\N	108	消防控制室总机房 4#机柜	0	0	f	1665294043	0	0	50	5	9	146	\N	\N	\N	\N
2600	近端01#	近端机	online	0	消防近端05#	\N	\N	\N	\N	\N	\N	10	2022-10-09 05:37:13	2024-05-28 22:00:03	\N	\N	SN202110521080010093	621edc7a2a79424fb4fff31acc609c19	192.168.1.109	\N	109	消防近端05#	0	0	f	1665294044	0	0	50	6	6	146	\N	\N	\N	\N
2601	远端01-1#	远端机	online	0	1号馆西侧 A385机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:37:13	2024-05-28 22:00:03	\N	2598	SN202110521080010092	0ed829f88b2044cdab6a2d3397cbc128	192.168.1.113	\N	113	1号馆西侧 A385机房	0	0	f	1665294046	0	0	50	5	9	151	\N	\N	\N	\N
2602	远端01-2#	远端机	online	0	1号馆东侧 A386机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:37:13	2024-05-28 22:00:03	\N	2598	SN202110521080010093	05ddfe694500478bb189685ad727d0f7	192.168.1.114	\N	114	1号馆东侧 A386机房	0	0	f	1665294051	0	0	50	5	9	\N	\N	\N	\N	\N
2603	远端01-3#	远端机	online	0	2号馆西侧 B265机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:37:13	2024-05-28 22:00:03	\N	2598	SN202110521080010094	b13bd517d0504206aa0c6a60fa0b680b	192.168.1.115	\N	115	2号馆西侧 B265机房	0	0	f	1665294050	0	0	50	5	9	\N	\N	\N	\N	\N
2604	远端01-4#	远端机	online	0	2号馆东侧 B556机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:37:13	2024-05-28 22:00:03	\N	2598	SN202110521080010095	fc56085933394f158be47b06950201c7	192.168.1.116	\N	116	2号馆东侧 B556机房	0	0	f	1665294050	0	0	50	5	9	\N	\N	\N	\N	\N
2605	远端02-1#	远端机	online	0	3号馆南侧 C655机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:37:13	2024-05-28 22:00:03	\N	2599	SN202110521080010096	fc0caf8b5e1e427eb3ab6137192b6bb2	192.168.1.117	\N	117	3号馆南侧 C655机房	0	0	f	1665294052	0	0	50	5	9	\N	\N	\N	\N	\N
2606	远端02-2#	远端机	online	0	3号馆北侧 C789机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:37:13	2024-05-28 22:00:03	\N	2599	SN202110521080010097	4b37552cbeb942d99eb34a04dddc95b4	192.168.1.118	\N	118	3号馆北侧 C789机房	0	0	f	1665294049	0	0	50	5	9	\N	\N	\N	\N	\N
2607	远端02-3#	远端机	online	0	4号馆南侧 D298机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:37:13	2024-05-28 22:00:03	\N	2599	SN202110521080010098	bf4f9c8e0e744a56af40772c5840790e	192.168.1.119	\N	119	4号馆南侧 D298机房	0	0	f	1665383776	0	0	50	5	9	\N	\N	\N	\N	\N
2608	远端02-4#	远端机	online	0	4号馆北侧 D777机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:37:13	2024-05-28 22:00:03	\N	2599	SN202110521080010099	3ce1b794f21e459f9513aca8ef115c8a	192.168.1.120	\N	120	4号馆北侧 D777机房	0	0	f	1665383776	0	0	50	5	9	\N	\N	\N	\N	\N
2609	远端01-1#	远端机	online	0	5号馆东侧 E584机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:37:13	2024-05-28 22:00:03	\N	2600	SN202110521080010100	8791c1e2682d4a818ff57288d7262c1e	192.168.1.121	\N	121	5号馆东侧 E584机房	0	0	f	1665383777	0	0	50	6	6	\N	\N	\N	\N	\N
2610	远端01-2#	远端机	online	0	5号馆西侧 E697机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:37:13	2024-05-28 22:00:03	\N	2600	SN202110521080010101	76dbde836ea74202af31cd6bd6d890cc	192.168.1.122	\N	122	5号馆西侧 E697机房	0	0	f	1665383777	0	0	50	6	6	\N	\N	\N	\N	\N
2611	远端01-3#	远端机	online	0	6号馆东侧 F668机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:37:13	2024-05-28 22:00:03	\N	2600	SN202110521080010102	d5fead9c56524970bc797529be7e266b	192.168.1.123	\N	123	6号馆东侧 F668机房	0	0	f	1665383778	0	0	50	6	6	\N	\N	\N	\N	\N
2612	远端01-4#	远端机	online	0	6号馆西侧 F067机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:37:13	2024-05-28 22:00:03	\N	2600	SN202110521080010103	816762b7e90f4001b8a1a10d9eb84401	192.168.1.124	\N	124	6号馆西侧 F067机房	0	0	f	1665383778	0	0	50	6	6	\N	\N	\N	\N	\N
2614	消防近端02#	近端机	online	0	消防近端07#	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:37:13	2024-05-28 22:00:03	\N	\N	SN202110521080010091	f816b0e3b9554df2833148d9e8bf706f	192.168.1.111	\N	111	消防近端07#	0	0	f	1665294045	0	0	50	5	10	147	\N	\N	\N	\N
2617	消防远端02-1#	远端机	online	0	EH东厅1F  EH586机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:37:13	2024-05-28 22:00:03	\N	2614	SN202110521080010108	40fe2d13e1044e09886e9317f8bf3fa5	192.168.1.129	\N	129	EH东厅1F  EH586机房	0	0	f	1665294061	0	0	50	5	10	\N	\N	\N	\N	\N
2618	消防远端02-2#	远端机	online	0	NH北厅1F NH678机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:37:13	2024-05-28 22:00:03	\N	2614	SN202110521080010109	51dc97937a764a988d1f8fbb10457b3e	192.168.1.130	\N	130	NH北厅1F NH678机房	0	0	f	1665294057	0	0	50	5	10	\N	\N	\N	\N	\N
2619	消防远端02-3#	远端机	online	0	WH西厅1F WH778机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:37:13	2024-05-28 22:00:03	\N	2614	SN202110521080010110	4f9f1296ba12424889ed2911f142f607	192.168.1.131	\N	131	WH西厅1F WH778机房	0	0	f	1665294057	0	0	50	5	10	\N	\N	\N	\N	\N
2620	消防远端02-4#	远端机	online	0	SH南厅1F SH878机房	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:37:13	2024-05-28 22:00:03	\N	2614	SN202110521080010111	3ad03e6748bb4f4484ba103dc5b41c7b	192.168.1.132	\N	132	SH南厅1F SH878机房	0	0	f	1665294056	0	0	50	5	10	\N	\N	\N	\N	\N
2621	消防远端03-2#	远端机	online	0	办公楼A座4F CA439弱电井	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:37:13	2024-05-28 22:00:03	\N	2399	SN202110521080010112	0cf6b945a3424039b81d7d5838fd651a	192.168.1.133	\N	133	办公楼A座4F CA439弱电井	0	0	f	1665294056	0	0	50	5	10	\N	\N	\N	\N	\N
2622	消防远端03-3#	远端机	online	0	办公楼B座3F CB338弱电井	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:37:13	2024-05-28 22:00:03	\N	2399	SN202110521080010113	ff529552df2c4435ade35a68d68900cf	192.168.1.134	\N	134	办公楼B座3F CB338弱电井	0	0	f	1665294064	0	0	50	5	10	\N	\N	\N	\N	\N
2623	消防远端03-4#	远端机	online	0	办公楼C座4F CC430弱电井	\N	\N	\N	\N	\N	\N	63	2022-10-09 05:37:13	2024-05-28 22:00:03	\N	2399	SN202110521080010114	ba6e939387c44191842f3b861d5a50ea	192.168.1.135	\N	135	办公楼C座4F CC430弱电井	0	0	f	1665294063	0	0	50	5	10	\N	\N	\N	\N	\N
2807	设备测试同步	信道机	offline		中心机房	\N	\N	\N	\N	\N	\N	1	2022-11-22 03:38:41	2022-11-22 03:38:41	\N	\N	SN001	381556cc1dc045849660860da3564316	192.16.3.3	\N	1	中心机房			f	\N			50	1	111	\N	\N	\N	\N	\N
3000	物业从站3#	信道机	online	0	消防控制室总机房1#机柜	\N	\N	\N	\N	\N	\N	9	2022-09-30 03:20:26	2024-05-28 22:00:03	\N	2311	SLR5300	aaf568b9c5644ff181380f10eb5306c8	192.168.1.66	\N	63	消防控制室总机房1#机柜	0	0	f	1665304000	0	0	50	3	5	\N	\N	\N	\N	\N
3016	DMR数字智能信道机 400MHz	信道机	online		地下夹层中心机房	121.50093	31.247795	\N	\N	\N	\N	1	2022-12-05 06:51:24	2024-05-28 22:00:03	\N	\N	YSPSMXI4022090007	e333a5ca4d6648088460b1f80a99f774	192.168.2.5	\N	1	地下夹层中心机房	1	1689752433DKva.jpeg	f	1682497153			50	17	94	150	[6, 7, 5, 2, 8, 4, 1, 3]	\N	\N	\N
3017	DMR数字智能信道机 400MHz	信道机	online		地下夹层中心机房	121.496842	31.246522	\N	\N	\N	\N	1	2022-12-05 06:51:24	2024-05-28 22:00:03	\N	\N	YSPSMXI4022090004	77ebfee5aece4bc0a159c61868a5b633	192.168.2.6	\N	2	地下夹层中心机房	1		f	1670223833			50	17	94	150	[6, 7, 2, 5, 8, 4, 1, 3]	\N	\N	\N
3018	智能光纤近端机	近端机	online		地下夹层中心机房	121.496834	31.246516	\N	\N	\N	\N	10	2022-12-05 06:51:24	2024-05-28 22:00:03	\N	\N	SN202210R2SI03002001	35cc58bbf17b425dbcc27a9c0928938c	192.168.2.7	\N	3	地下夹层中心机房	1		f	1670223831			50	17	94	150	[8, 21]	\N	\N	\N
3019	智能远端光纤直放站	远端机	online		室外10号灯杆	121.496821	31.246481	\N	\N	\N	\N	11	2022-12-05 06:51:24	2024-05-28 22:00:03	\N	3018	SN202210R3SI14002003	51022dc93f78438c92a4e9556ed24121	2.7.0.1	\N	4	室外10号灯杆	1		f	1670223830			50	17	94	152	[8, 21]	\N	\N	\N
3020	智能远端光纤直放站	远端机	online		地下夹层中心机房	121.499248	31.246852	\N	\N	\N	\N	11	2022-12-05 06:51:24	2024-05-28 22:00:03	\N	3018	SN202210R3SI14002002	24ee00d1582d43cf879ff560c6210b4c	2.7.0.2	\N	5	地下夹层中心机房	1		f	1670223828			50	17	94	153	[8, 21]	\N	\N	\N
3021	智能光纤远端直放站	远端机	online		室外20号灯杆	121.497038	31.24588	\N	\N	\N	\N	11	2022-12-05 06:51:24	2024-05-28 22:00:03	\N	3018	SN202210R3SI14002001	93742e2280e341dfaea6a3a8c55f906b	2.7.0.3	\N	6	室外20号灯杆	1		f	1670223827			50	17	94	154	[8, 21]	\N	\N	\N
3022	智能远端光纤直放站	远端机	online		地下管廊	121.500744	31.24755	\N	\N	\N	\N	11	2022-12-05 06:51:24	2024-05-28 22:00:03	\N	3018	SN202208R3SI14001004	53214309b53f456fa9382d4fac12f8d5	2.7.0.4	\N	7	地下管廊	1		f	1689660371			50	17	94	155	[8, 21]	\N	\N	\N
3068	DMR数字智能信道机	信道机	online		办公区域东侧	103.7527826	1.3285551	\N	\N	\N	\N	1	2023-03-07 08:30:13	2024-05-28 22:00:03	\N	\N	YSPSMXI4022090002	b5e3fba82eb84877866105f02340bac7	192.168.2.10	\N	2	办公区域东侧	1	1678180364wYNp.jpg	f	1678178406			50	19	101	157	[8, 4, 7, 6, 5, 2, 1, 3]	\N	\N	\N
3069	智能模拟近端机	近端机	online		办公区域东侧	103.75279	1.32859	\N	\N	\N	\N	10	2023-03-07 08:30:13	2024-05-28 22:00:03	\N	\N	SN202211R2SI03002011	7607b9aab3524273a2da4a9dc13210ad	192.168.2.15	\N	4	办公区域东侧	1	1678180372dx3e.jpg	f	1678178407			50	19	101	157	[6, 20, 24, 16, 12, 23, 11, 5, 8, 21, 25, 32, 22, 10]	\N	\N	\N
3070	DMR数字常规信道机	信道机	online		办公区域东侧	103.75276	1.32858	\N	\N	\N	\N	115	2023-03-07 08:30:13	2024-05-28 22:00:03	\N	\N	478IUA0519	7ab7aae5263546de97157233b2971292	192.168.2.11	\N	8	办公区域东侧	1	1678180381tzkN.jpg	f	1678178407			50	19	101	157	[8, 4, 1, 3, 6, 7, 2, 5]	\N	\N	\N
3443	DMR数字智能信道机	信道机	online		展示机柜#1	121.382968	31.2452	13	15	\N	\N	1	2023-04-25 07:04:07	2024-05-28 22:00:03	\N	\N	YSPSMXI4022090008	8874aed291b347acaba1ac228b255136	192.168.2.11	\N	1	展示机柜#1	1		f	1683274107			50	25	88	\N	\N	\N	\N	\N
3485	DMR数字智能信道机（1）	信道机	online		消控中心	121.384226	31.246437	22	4	\N	\N	109	2023-06-26 10:15:27	2024-05-28 22:00:03	\N	\N	202112SMX13001001	4a134fa6e45b4c63aa8239bd257b9bbe	192.168.124.10	\N	182	消控中心	1	1687833737eR2n.JPG	f	1687828790			50	25	103	184	\N	\N	\N	\N
3486	DMR数字智能信道机（2）	信道机	online		消控中心	121.383878	31.246375	5	4	\N	\N	109	2023-06-26 10:15:27	2024-05-28 22:00:03	\N	\N	202112SMX13001003	25a6dbc62f204c2f8b8fe080a7f904ec	192.168.124.11	\N	183	消控中心	1	1687833737eR2n.JPG	f	1687828790			50	25	103	184	\N	\N	\N	\N
3487	DMR数字智能信道机（3）	信道机	online		消控中心	121.38386	31.246491	5	4	\N	\N	109	2023-06-26 10:15:27	2024-05-28 22:00:03	\N	\N	202112SMX13001002	c356bab5bc3e46b483fa1c463d70a33e	192.168.124.12	\N	184	消控中心	1	1687833737eR2n.JPG	f	1687828791			50	25	103	184	\N	\N	\N	\N
3488	智能光纤近端机 350-450MHz（1）	近端机	online		消控中心	121.384238	31.246419	\N	\N	\N	\N	10	2023-06-26 10:15:27	2024-05-28 22:00:03	\N	\N	2021122SI03001002	14dabb06207748fa81eec5e0bbcdbaa5	192.168.124.14	\N	185	消控中心	1	1687833737eR2n.JPG	f	1687828792			50	25	103	184	\N	\N	\N	\N
3489	智能光纤近端机 350-450MHz（2）	近端机	online		消控中心	121.38425	31.246424	\N	\N	\N	\N	10	2023-06-26 10:15:27	2024-05-28 22:00:03	\N	\N	SN2022072SI03001002	95260b460baa43af86057f37b5695016	192.168.124.15	\N	186	消控中心	1	1687833737eR2n.JPG	f	1687828793			50	25	103	184	\N	\N	\N	\N
3490	智能光纤近端机 350-450MHz（3）	近端机	online		消控中心	121.384217	31.24643	\N	\N	\N	\N	10	2023-06-26 10:15:27	2024-05-28 22:00:03	\N	\N	SN20211052108001003	64b4abc4e4db4cb5acf1b27e19933035	192.168.124.16	\N	187	消控中心	1	1687833737eR2n.JPG	f	1687828793			50	25	103	184	\N	\N	\N	\N
3491	智能光纤近端机 350-450MHz（4）	近端机	online		消控中心	121.384225	31.246424	\N	\N	\N	\N	10	2023-06-26 10:15:27	2024-05-28 22:00:03	\N	\N	SN2022072SI03001007	07a5c9fedd444f8e8bb020014c2c7dbc	192.168.124.17	\N	188	消控中心	1	1687833737eR2n.JPG	f	1687828794			50	25	103	184	\N	\N	\N	\N
3492	智能光纤近端机 350-450MHz（5）	近端机	online		消控中心	121.383977	31.246266	22	12	\N	\N	10	2023-06-26 10:15:27	2024-05-28 22:00:03	\N	\N	SN2022072SI03001006	fa2aca90bf284f7a8ac6d09fd76b2707	192.168.124.18	\N	189	消控中心	1	1687833737eR2n.JPG	f	1687828794			50	25	103	184	\N	\N	\N	\N
3493	智能光纤近端机 350-450MHz（6）	近端机	online		消控中心	121.384222	31.246426	\N	\N	\N	\N	10	2023-06-26 10:15:27	2024-05-28 22:00:03	\N	\N	SN2022072SI03001005	32d50f3977da4dff968d9b2033797dc4	192.168.124.19	\N	212	消控中心	1	1687833737eR2n.JPG	f	1687828795			50	25	103	184	\N	\N	\N	\N
3494	智能光纤近端机 350-450MHz（7）	近端机	online		消控中心	121.384215	31.246411	\N	\N	\N	\N	10	2023-06-26 10:15:27	2024-05-28 22:00:03	\N	\N	2021122SIO3001006	3819ee97b1334d2d91db56606e539e67	192.168.124.13	\N	218	消控中心	1	1687833737eR2n.JPG	f	1687828796			50	25	103	184	\N	\N	\N	\N
3545	智能光纤远端直放站 350MHz 10W（1-1）	远端机	online		东塔 43F	121.385078	31.246731	\N	\N	\N	\N	63	2023-06-26 10:15:27	2024-05-28 22:00:03	\N	3488	SN2021123SI33001010	2f2051f7449b46d59834e5129faf7530	14.0.0.1	\N	190	东塔 43F	1	1687833981cZeg.jpg	f	1687828799			50	25	103	185	\N	\N	\N	\N
3546	智能光纤远端直放站 350MHz 10W（1-2）	远端机	online		东塔 30F	121.385044	31.24669	\N	\N	\N	\N	110	2023-06-26 10:15:27	2024-05-28 22:00:03	\N	3488	SN2021123SI33001012	7b1dea5bc27746999d56840dfb4d5e69	14.0.0.2	\N	191	东塔 30F	1	1687833981cZeg.jpg	f	1687828800			50	25	103	185	\N	\N	\N	\N
3547	智能光纤远端直放站 350MHz 10W（1-3）	远端机	online		东塔 29F	121.385233	31.246621	\N	\N	\N	\N	63	2023-06-26 10:15:27	2024-05-28 22:00:03	\N	3488	SN2021123SI330010024	96edc7aae8ae4ba496a7086c24b8d217	14.0.0.3	\N	192	东塔 29F	1	1687833981cZeg.jpg	f	1687828801			50	25	103	185	\N	\N	\N	\N
3548	智能光纤远端直放站 350MHz 10W（1-4）	远端机	online		东塔 14F	121.384987	31.246708	\N	\N	\N	\N	63	2023-06-26 10:15:27	2024-05-28 22:00:03	\N	3488	SN2021123SI33001018	5ac932f5b4604ef984cbdfa7722f2b7b	14.0.0.4	\N	193	东塔 14F	1	1687833981cZeg.jpg	f	1687828802			50	25	103	185	\N	\N	\N	\N
3549	智能光纤远端直放站 350MHz 10W（5-1）	远端机	online		B3 2井	121.383539	31.245624	\N	\N	\N	\N	63	2023-06-26 10:15:27	2024-05-28 22:00:03	\N	3492	SN2021123SI33001004	8167027fb16742928adadc9e8a7ffaf4	18.0.0.1	\N	194	B3 2井	1	1687833981cZeg.jpg	f	1687828802			50	25	103	189	\N	\N	\N	\N
3550	智能光纤远端直放站 350MHz 10W（5-2）	远端机	online		B3 1井	121.383251	31.244821	\N	\N	\N	\N	63	2023-06-26 10:15:27	2024-05-28 22:00:03	\N	3492	SN2021123SI33001024	5ec0c47d52164c7da16b157dde693c5e	18.0.0.2	\N	195	B3 1井	1	1687833981cZeg.jpg	f	1687828803			50	25	103	189	\N	\N	\N	\N
3551	智能光纤远端直放站 350MHz 10W（5-3）	远端机	online		B4 3井	121.382768	31.24502	\N	\N	\N	\N	63	2023-06-26 10:15:27	2024-05-28 22:00:03	\N	3492	SN2021123SI33001023	52048bfe6cdf4a5fbd1928575ab1841c	18.0.0.3	\N	196	B4 3井	1	1687833981cZeg.jpg	f	1687828804			50	25	103	189	\N	\N	\N	\N
3552	智能光纤远端直放站 350MHz 10W（5-4）	远端机	online		B4 4井	121.382949	31.245637	\N	\N	\N	\N	63	2023-06-26 10:15:27	2024-05-28 22:00:03	\N	3492	SN2021123SI33001019	54389f6557e6459b981cfe762bdfb7f1	18.0.0.4	\N	197	B4 4井	1	1687833981cZeg.jpg	f	1687828805			50	25	103	189	\N	\N	\N	\N
3553	智能光纤远端直放站 350MHz 10W（2-1）	远端机	online		东塔 15F	121.384237	31.247242	\N	\N	\N	\N	63	2023-06-26 10:15:27	2024-05-28 22:00:03	\N	3489	SN2021123SI33001027	86bb4cddd3194c90ae5228cdce73802d	15.0.0.1	\N	198	东塔 15F	1	1687833981cZeg.jpg	f	1687828806			50	25	103	186	\N	\N	\N	\N
3554	智能光纤远端直放站 350MHz 10W（2-2）	远端机	online		东塔 6F	121.384762	31.247207	\N	\N	\N	\N	63	2023-06-26 10:15:27	2024-05-28 22:00:03	\N	3489	SN2021123SI33001003	43e457d1f0ae4caaae91f0bd8e2c56f1	15.0.0.2	\N	199	东塔 6F	1	1687833981cZeg.jpg	f	1687828807			50	25	103	186	\N	\N	\N	\N
3555	智能光纤远端直放站 350MHz 10W（2-3）	远端机	online		东塔 5F	121.384628	31.24702	\N	\N	\N	\N	63	2023-06-26 10:15:27	2024-05-28 22:00:03	\N	3489	SN2021123SI33001014	e2c49ce969094b3a86882caf72a7faf3	15.0.0.3	\N	200	东塔 5F	1	1687833981cZeg.jpg	f	1687828810			50	25	103	186	\N	\N	\N	\N
3556	智能光纤远端直放站 350MHz 10W（2-4）	远端机	online		西塔 43F	121.384122	31.247045	\N	\N	\N	\N	63	2023-06-26 10:15:27	2024-05-28 22:00:03	\N	3489	SN2021123SI33001006	98e6495ecdb747f1a3fcc065469056b8	15.0.0.4	\N	201	西塔 43F	1	1687833981cZeg.jpg	f	1687828810			50	25	103	186	\N	\N	\N	\N
3557	智能光纤远端直放站 350MHz 10W（4-1）	远端机	online		西塔 6F	121.384473	31.245088	\N	\N	\N	\N	63	2023-06-26 10:15:27	2024-05-28 22:00:03	\N	3491	SN2021123SI33001002	9faa5b1f020340db88e1cefef4428e7b	17.0.0.1	\N	202	西塔 6F	1	1687833981cZeg.jpg	f	1687828811			50	25	103	188	\N	\N	\N	\N
3558	智能光纤远端直放站 350MHz 10W（4-2）	远端机	online		西塔 5F	121.384199	31.244482	\N	\N	\N	\N	110	2023-06-26 10:15:27	2024-05-28 22:00:03	\N	3491	SN2021123SI33001021	a955f2edbddc433fa0d309644f73620e	17.0.0.2	\N	203	西塔 5F	1	1687833981cZeg.jpg	f	1687828812			50	25	103	188	[21]	\N	\N	\N
3559	智能光纤远端直放站 350MHz 10W（4-3）	远端机	online		B3 6井	121.383489	31.244721	\N	\N	\N	\N	63	2023-06-26 10:15:27	2024-05-28 22:00:03	\N	3491	SN2021123SI33001001	663678e6b77c46cc9f6edb532e2d3848	17.0.0.3	\N	204	B3 6井	1	1687833981cZeg.jpg	f	1687828812			50	25	103	188	\N	\N	\N	\N
3560	智能光纤远端直放站 350MHz 10W（4-4）	远端机	online		B3 5井	121.383822	31.245263	\N	\N	\N	\N	63	2023-06-26 10:15:27	2024-05-28 22:00:03	\N	3491	2021123SI330010011	4240fd2d9bce4799a1ab1821a91708b7	17.0.0.4	\N	205	B3 5井	1	1687833981cZeg.jpg	f	1687828813			50	25	103	188	\N	\N	\N	\N
3561	智能光纤远端直放站 350MHz 10W（3-1）	远端机	online		西塔 30F	121.384914	31.246013	\N	\N	\N	\N	63	2023-06-26 10:15:27	2024-05-28 22:00:03	\N	3490	SN2021123SI33001022	11e0458f8034496e8c73c428d93db672	16.0.0.1	\N	206	西塔 30F	1	1687833981cZeg.jpg	f	1687828813			50	25	103	187	\N	\N	\N	\N
3562	智能光纤远端直放站 350MHz 10W（3-2）	远端机	online		西塔 29F	121.384707	31.245395	\N	\N	\N	\N	63	2023-06-26 10:15:27	2024-05-28 22:00:03	\N	3490	SN2021123SI33001016	ce33ff9ee81d45ff990bbe692f945bdc	16.0.0.2	\N	207	西塔 29F	1	1687833981cZeg.jpg	f	1687828814			50	25	103	187	\N	\N	\N	\N
3563	智能光纤远端直放站 350MHz 10W（3-3）	远端机	online		西塔 15F	121.384053	31.245731	\N	\N	\N	\N	63	2023-06-26 10:15:27	2024-05-28 22:00:03	\N	3490	SN2021123SI33001020	2d4119a6970a4e708a4db642902181d3	16.0.0.3	\N	208	西塔 15F	1	1687833981cZeg.jpg	f	1687828815			50	25	103	187	\N	\N	\N	\N
3564	智能光纤远端直放站 350MHz 10W（3-4）	远端机	online		西塔 14F	121.384415	31.246251	\N	\N	\N	\N	63	2023-06-26 10:15:27	2024-05-28 22:00:03	\N	3490	SN2021123SI33001025	572a5d591de44773b81baab02f861e2c	16.0.0.4	\N	209	西塔 14F	1	1687833981cZeg.jpg	f	1687828815			50	25	103	187	\N	\N	\N	\N
3565	智能光纤远端直放站 350MHz 10W（6-1）	远端机	online		1F 6#	121.384084	31.246451	\N	\N	\N	\N	63	2023-06-26 10:15:27	2024-05-28 22:00:03	\N	3494	SN2021123SI33001005	c3a5934756eb41fcbb8cc8f050375396	13.0.0.1	\N	213	1F 6#	1	1687833981cZeg.jpg	f	1687828818			50	25	103	190	\N	\N	\N	\N
3566	智能光纤远端直放站 350MHz 10W（6-2）	远端机	online		1F 4#	121.383843	31.245837	\N	\N	\N	\N	63	2023-06-26 10:15:27	2024-05-28 22:00:03	\N	3494	SN2021123SI33001007	41a71113c959441f87b7b8dc38f4d160	13.0.0.2	\N	214	1F 4#	1	1687833981cZeg.jpg	f	1687828818			50	25	103	190	[21]	\N	\N	\N
10049	对讲机-989	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:50:36	2022-04-07 01:50:36	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	989	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
3567	智能光纤远端直放站 350MHz 10W（6-3）	远端机	online		1F 5#	121.383094	31.245997	\N	\N	\N	\N	63	2023-06-26 10:15:27	2024-05-28 22:00:03	\N	3494	SN20210952109801016	ce9e06edd9994463904b6885b83d4908	13.0.0.3	\N	215	1F 5#	1	1687833981cZeg.jpg	f	1687828819			50	25	103	190	\N	\N	\N	\N
3568	智能光纤远端直放站 350MHz 10W（6-4）	远端机	online		1F 1#	121.384534	31.245817	\N	\N	\N	\N	63	2023-06-26 10:15:27	2024-05-28 22:00:03	\N	3494	SN20210952109801017	2b6f6665bcd04349880fd1fe1b1458bb	13.0.0.4	\N	216	1F 1#	1	1687833981cZeg.jpg	f	1687828820			50	25	103	190	[21]	\N	\N	\N
8066	智能信道01	信道机	online		1	121.377618	31.278355	53	109	\N	\N	1	2024-08-30 10:30:35	2024-08-30 10:30:35	\N	\N	YSPSMXI4022090008	74062de7e9654f1cbbe9fdd499494971	192.168.2.11	\N	17	1	1	1700645433G9IC.png	t	1724900788			50	35	433	193	\N	\N	\N	\N
8067	智能信道002	信道机	online		2323	121.377644	31.278421	53	109	\N	\N	1	2024-08-30 10:30:35	2024-08-30 10:30:35	\N	\N	YSPSMXI4022090001	c05d02b48d104a37aa1d9dc8890f7187	192.168.2.12	\N	18	2323	1		f	1724900790			50	35	433	193	\N	\N	\N	\N
8069	212	近端机	online		12	121.377542	31.278376	53	109	\N	\N	111	2024-08-30 10:30:35	2024-08-30 10:30:35	\N	\N	\N	0bbe6211352c4b1bb7fddb8cae2048d7	192.168.2.14	\N	20	12	1		f	1724900791			50	35	433	193	[5, 6, 8, 10, 22, 32, 21, 25, 20, 24, 16, 23, 11, 12]	\N	\N	\N
8070	121	远端机	online		12	121.377619	31.278316	2	1	\N	\N	11	2024-08-30 10:30:35	2024-08-30 10:30:35	\N	8080	SN202208R3SI14001001	af65903f34634d6e84bebe44203584eb	192.168.3.1	\N	21	12	1		t	1724900792			50	35	433	194	\N	\N	\N	\N
8077	A01	充电座	online		A	121.377717	31.278377	\N	\N	\N	\N	116	2024-08-30 10:30:35	2024-08-30 12:39:03	\N	\N	LSGTC6P032024010101	36a71fedb215489fae3ece46342ea007	192.168.2.10	\N	23	A	1		f	1716942046			50	35	433	\N	\N	A	A01	\N
8080	wqw	近端机	online		1	\N	\N	\N	\N	\N	\N	10	2024-08-30 10:30:35	2024-08-30 10:30:35	\N	\N	SN2022072SI03001001	ccbd5907d961456b9f85b1081afb2753	192.168.2.13	\N	19	1			t	1724900793			50	35	433	193	\N	\N	\N	\N
10001	对讲机-941	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:47:44	2022-04-07 01:47:44	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	941	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10002	对讲机-942	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:47:44	2022-04-07 01:47:44	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	942	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10003	对讲机-943	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:47:44	2022-04-07 01:47:44	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	943	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10004	对讲机-944	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:47:44	2022-04-07 01:47:44	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	944	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10005	对讲机-945	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:47:44	2022-04-07 01:47:44	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	945	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10006	对讲机-946	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:47:44	2022-04-07 01:47:44	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	946	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10007	对讲机-947	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:47:44	2022-04-07 01:47:44	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	947	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10008	对讲机-948	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:47:44	2022-04-07 01:47:44	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	948	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10009	对讲机-949	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:47:44	2022-04-07 01:47:44	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	949	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10010	对讲机-950	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:47:44	2022-04-07 01:47:44	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	950	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10011	对讲机-951	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:47:44	2022-04-07 01:47:44	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	951	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10012	对讲机-952	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:47:44	2022-04-07 01:47:44	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	952	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10013	对讲机-953	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:47:44	2022-04-07 01:47:44	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	953	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10014	对讲机-954	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:47:44	2022-04-07 01:47:44	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	954	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10015	对讲机-955	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:47:44	2022-04-07 01:47:44	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	955	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10016	对讲机-956	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:47:44	2022-04-07 01:47:44	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	956	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10017	对讲机-957	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:47:44	2022-04-07 01:47:44	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	957	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10018	对讲机-958	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:47:44	2022-04-07 01:47:44	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	958	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10019	对讲机-959	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:47:44	2022-04-07 01:47:44	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	959	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10020	对讲机-960	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:47:44	2022-04-07 01:47:44	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	960	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10021	对讲机-961	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:47:44	2022-04-07 01:47:44	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	961	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10022	对讲机-962	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:47:44	2022-04-07 01:47:44	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	962	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10023	对讲机-963	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:47:44	2022-04-07 01:47:44	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	963	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10024	对讲机-964	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:47:44	2022-04-07 01:47:44	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	964	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10025	对讲机-965	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:47:44	2022-04-07 01:47:44	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	965	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10026	对讲机-966	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:47:44	2022-04-07 01:47:44	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	966	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10027	对讲机-967	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:47:44	2022-04-07 01:47:44	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	967	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10028	对讲机-968	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:47:44	2022-04-07 01:47:44	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	968	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10029	对讲机-969	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:47:44	2022-04-07 01:47:44	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	969	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10030	对讲机-970	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:47:44	2022-04-07 01:47:44	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	970	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10031	对讲机-971	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:50:36	2022-04-07 01:50:36	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	971	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10032	对讲机-972	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:50:36	2022-04-07 01:50:36	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	972	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10033	对讲机-973	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:50:36	2022-04-07 01:50:36	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	973	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10034	对讲机-974	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:50:36	2022-04-07 01:50:36	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	974	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10035	对讲机-975	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:50:36	2022-04-07 01:50:36	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	975	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10036	对讲机-976	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:50:36	2022-04-07 01:50:36	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	976	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10037	对讲机-977	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:50:36	2022-04-07 01:50:36	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	977	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10038	对讲机-978	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:50:36	2022-04-07 01:50:36	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	978	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10039	对讲机-979	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:50:36	2022-04-07 01:50:36	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	979	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10040	对讲机-980	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:50:36	2022-04-07 01:50:36	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	980	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10041	对讲机-981	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:50:36	2022-04-07 01:50:36	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	981	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10042	对讲机-982	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:50:36	2022-04-07 01:50:36	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	982	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10043	对讲机-983	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:50:36	2022-04-07 01:50:36	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	983	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10044	对讲机-984	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:50:36	2022-04-07 01:50:36	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	984	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10045	对讲机-985	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:50:36	2022-04-07 01:50:36	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	985	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10046	对讲机-986	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:50:36	2022-04-07 01:50:36	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	986	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10050	对讲机-990	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:50:36	2022-04-07 01:50:36	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	990	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10051	对讲机-991	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:50:36	2022-04-07 01:50:36	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	991	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10052	对讲机-992	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:50:36	2022-04-07 01:50:36	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	992	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10053	对讲机-993	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:50:36	2022-04-07 01:50:36	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	993	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10054	对讲机-994	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:50:36	2022-04-07 01:50:36	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	994	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10055	对讲机-995	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:50:36	2022-04-07 01:50:36	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	995	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10056	对讲机-996	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:51:52	2022-04-07 01:51:52	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	996	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10057	对讲机-997	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:51:52	2022-04-07 01:51:52	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	997	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10058	对讲机-998	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:51:52	2022-04-07 01:51:52	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	998	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10059	对讲机-999	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:51:52	2022-04-07 01:51:52	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	999	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10060	对讲机-1000	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:51:52	2022-04-07 01:51:52	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1000	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10061	对讲机-1001	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:51:52	2022-04-07 01:51:52	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1001	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10062	对讲机-1002	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:51:52	2022-04-07 01:51:52	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1002	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10063	对讲机-1003	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:51:52	2022-04-07 01:51:52	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1003	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10064	对讲机-1004	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:51:52	2022-04-07 01:51:52	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1004	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10065	对讲机-1005	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:51:52	2022-04-07 01:51:52	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1005	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10066	对讲机-1006	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:51:52	2022-04-07 01:51:52	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1006	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10067	对讲机-1007	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:51:52	2022-04-07 01:51:52	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1007	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10068	对讲机-1008	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:51:52	2022-04-07 01:51:52	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1008	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10069	对讲机-1009	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:51:52	2022-04-07 01:51:52	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1009	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10070	对讲机-1010	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:51:52	2022-04-07 01:51:52	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1010	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10071	对讲机-1011	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:51:52	2022-04-07 01:51:52	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1011	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10072	对讲机-1012	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:51:52	2022-04-07 01:51:52	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1012	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10073	对讲机-1013	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:51:52	2022-04-07 01:51:52	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1013	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10074	对讲机-1014	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:51:52	2022-04-07 01:51:52	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1014	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10075	对讲机-1015	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:51:52	2022-04-07 01:51:52	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1015	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10076	对讲机-1016	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1016	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10077	对讲机-1017	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1017	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10078	对讲机-1018	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1018	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10079	对讲机-1019	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1019	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10080	对讲机-1020	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1020	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10081	对讲机-1021	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1021	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10082	对讲机-1022	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1022	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10083	对讲机-1023	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1023	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10084	对讲机-1024	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1024	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10085	对讲机-1025	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1025	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10086	对讲机-1026	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1026	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10087	对讲机-1027	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1027	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10088	对讲机-1028	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1028	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10089	对讲机-1029	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1029	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10090	对讲机-1030	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1030	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10091	对讲机-1031	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1031	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10092	对讲机-1032	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1032	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10093	对讲机-1033	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1033	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10094	对讲机-1034	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1034	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10095	对讲机-1035	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1035	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10096	对讲机-1036	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1036	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10097	对讲机-1037	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1037	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10098	对讲机-1038	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1038	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10099	对讲机-1039	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1039	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10100	对讲机-1040	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1040	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10101	对讲机-1041	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1041	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10102	对讲机-1042	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1042	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10103	对讲机-1043	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1043	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10104	对讲机-1044	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1044	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10105	对讲机-1045	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1045	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10106	对讲机-1046	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1046	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10107	对讲机-1047	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1047	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10108	对讲机-1048	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1048	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10109	对讲机-1049	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1049	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10110	对讲机-1050	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1050	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10111	对讲机-1051	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1051	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10112	对讲机-1052	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1052	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10113	对讲机-1053	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1053	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10114	对讲机-1054	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1054	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10115	对讲机-1055	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1055	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10116	对讲机-1056	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1056	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10117	对讲机-1057	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1057	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10118	对讲机-1058	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1058	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10119	对讲机-1059	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1059	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10120	对讲机-1060	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1060	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10121	对讲机-1061	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1061	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10122	对讲机-1062	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1062	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10123	对讲机-1063	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1063	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10124	对讲机-1064	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1064	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10125	对讲机-1065	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1065	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10126	对讲机-1066	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1066	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10127	对讲机-1067	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1067	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10128	对讲机-1068	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1068	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10129	对讲机-1069	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1069	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10130	对讲机-1070	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1070	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10131	对讲机-1071	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1071	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10132	对讲机-1072	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1072	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10133	对讲机-1073	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1073	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10134	对讲机-1074	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1074	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10135	对讲机-1075	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1075	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10136	对讲机-1076	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1076	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10137	对讲机-1077	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1077	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10138	对讲机-1078	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1078	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10139	对讲机-1079	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1079	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10140	对讲机-1080	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1080	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10141	对讲机-1081	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1081	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10142	对讲机-1082	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1082	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10143	对讲机-1083	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1083	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10144	对讲机-1084	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1084	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10145	对讲机-1085	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1085	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10146	对讲机-1086	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1086	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10147	对讲机-1087	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1087	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10148	对讲机-1088	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1088	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10149	对讲机-1089	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1089	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10150	对讲机-1090	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1090	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10151	对讲机-1091	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1091	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10152	对讲机-1092	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1092	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10153	对讲机-1093	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1093	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10154	对讲机-1094	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1094	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10155	对讲机-1095	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 01:53:11	2022-04-07 01:53:11	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1095	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10156	对讲机-1096	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:00:42	2022-04-07 02:00:42	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1096	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10157	对讲机-1097	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:00:42	2022-04-07 02:00:42	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1097	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10158	对讲机-1098	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:00:42	2022-04-07 02:00:42	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1098	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10159	对讲机-1099	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:00:42	2022-04-07 02:00:42	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1099	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10160	对讲机-1100	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:00:42	2022-04-07 02:00:42	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1100	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10161	对讲机-1101	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:00:42	2022-04-07 02:00:42	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1101	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10162	对讲机-1102	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:00:42	2022-04-07 02:00:42	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1102	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10163	对讲机-1103	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:00:42	2022-04-07 02:00:42	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1103	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10164	对讲机-1104	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:00:42	2022-04-07 02:00:42	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1104	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10165	对讲机-1105	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:00:42	2022-04-07 02:00:42	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1105	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10166	对讲机-1106	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:00:42	2022-04-07 02:00:42	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1106	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10167	对讲机-1107	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:00:42	2022-04-07 02:00:42	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1107	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10168	对讲机-1108	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:00:42	2022-04-07 02:00:42	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1108	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10169	对讲机-1109	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:00:42	2022-04-07 02:00:42	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1109	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10170	对讲机-1110	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:00:42	2022-04-07 02:00:42	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1110	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10171	对讲机-1111	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:00:42	2022-04-07 02:00:42	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1111	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10172	对讲机-1112	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:00:42	2022-04-07 02:00:42	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1112	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10173	对讲机-1113	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:00:42	2022-04-07 02:00:42	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1113	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10174	对讲机-1114	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:00:42	2022-04-07 02:00:42	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1114	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10175	对讲机-1115	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:00:42	2022-04-07 02:00:42	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1115	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10176	对讲机-1116	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:01:37	2022-04-07 02:01:37	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1116	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10177	对讲机-1117	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:01:37	2022-04-07 02:01:37	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1117	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10178	对讲机-1118	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:01:37	2022-04-07 02:01:37	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1118	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10179	对讲机-1119	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:01:37	2022-04-07 02:01:37	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1119	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10180	对讲机-1120	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:01:37	2022-04-07 02:01:37	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1120	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10181	对讲机-1121	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:01:37	2022-04-07 02:01:37	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1121	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10182	对讲机-1122	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:01:37	2022-04-07 02:01:37	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1122	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10183	对讲机-1123	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:01:37	2022-04-07 02:01:37	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1123	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10184	对讲机-1124	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:01:37	2022-04-07 02:01:37	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1124	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10185	对讲机-1125	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:01:37	2022-04-07 02:01:37	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1125	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10186	对讲机-1126	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:01:37	2022-04-07 02:01:37	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1126	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10187	对讲机-1127	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:01:37	2022-04-07 02:01:37	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1127	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10188	对讲机-1128	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:01:37	2022-04-07 02:01:37	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1128	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10189	对讲机-1129	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:01:37	2022-04-07 02:01:37	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1129	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10190	对讲机-1130	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:01:37	2022-04-07 02:01:37	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1130	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10191	对讲机-1131	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:02:29	2022-04-07 02:02:29	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1131	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10192	对讲机-1132	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:02:29	2022-04-07 02:02:29	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1132	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10193	对讲机-1133	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:02:29	2022-04-07 02:02:29	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1133	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10194	对讲机-1134	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:02:29	2022-04-07 02:02:29	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1134	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10195	对讲机-1135	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:02:29	2022-04-07 02:02:29	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1135	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10196	对讲机-1136	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:02:29	2022-04-07 02:02:29	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1136	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10197	对讲机-1137	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:02:29	2022-04-07 02:02:29	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1137	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10198	对讲机-1138	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:02:29	2022-04-07 02:02:29	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1138	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10199	对讲机-1139	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:02:29	2022-04-07 02:02:29	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1139	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10200	对讲机-1140	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:02:29	2022-04-07 02:02:29	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1140	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10201	对讲机-1141	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:02:29	2022-04-07 02:02:29	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1141	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10202	对讲机-1142	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:02:29	2022-04-07 02:02:29	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1142	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10203	对讲机-1143	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:02:29	2022-04-07 02:02:29	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1143	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10204	对讲机-1144	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:02:29	2022-04-07 02:02:29	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1144	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10205	对讲机-1145	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:02:29	2022-04-07 02:02:29	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1145	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10206	对讲机-1146	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:02:29	2022-04-07 02:02:29	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1146	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10207	对讲机-1147	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:02:29	2022-04-07 02:02:29	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1147	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10208	对讲机-1148	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:02:29	2022-04-07 02:02:29	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1148	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10209	对讲机-1149	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:02:29	2022-04-07 02:02:29	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1149	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10210	对讲机-1150	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:02:29	2022-04-07 02:02:29	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1150	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10211	对讲机-1151	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:03:26	2022-04-07 02:03:26	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1151	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10212	对讲机-1152	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:03:26	2022-04-07 02:03:26	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1152	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10213	对讲机-1153	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:03:26	2022-04-07 02:03:26	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1153	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10214	对讲机-1154	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:03:26	2022-04-07 02:03:26	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1154	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10215	对讲机-1155	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:03:26	2022-04-07 02:03:26	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1155	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10216	对讲机-1156	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:03:26	2022-04-07 02:03:26	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1156	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10217	对讲机-1157	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:03:26	2022-04-07 02:03:26	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1157	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10218	对讲机-1158	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:03:26	2022-04-07 02:03:26	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1158	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10219	对讲机-1159	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:03:26	2022-04-07 02:03:26	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1159	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10220	对讲机-1160	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:03:26	2022-04-07 02:03:26	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1160	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10221	对讲机-1161	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:03:26	2022-04-07 02:03:26	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1161	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10222	对讲机-1162	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:03:26	2022-04-07 02:03:26	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1162	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10223	对讲机-1163	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:03:26	2022-04-07 02:03:26	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1163	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10224	对讲机-1164	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:03:26	2022-04-07 02:03:26	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1164	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10225	对讲机-1165	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:03:26	2022-04-07 02:03:26	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1165	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10226	对讲机-1166	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:05:15	2022-04-07 02:05:15	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1166	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10227	对讲机-1167	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:05:15	2022-04-07 02:05:15	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1167	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10228	对讲机-1168	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:05:15	2022-04-07 02:05:15	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1168	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10229	对讲机-1169	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:05:15	2022-04-07 02:05:15	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1169	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10230	对讲机-1170	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:05:15	2022-04-07 02:05:15	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1170	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10231	对讲机-1171	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:05:15	2022-04-07 02:05:15	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1171	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10232	对讲机-1172	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:05:15	2022-04-07 02:05:15	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1172	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10233	对讲机-1173	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:05:15	2022-04-07 02:05:15	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1173	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10234	对讲机-1174	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:05:15	2022-04-07 02:05:15	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1174	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10235	对讲机-1175	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:05:15	2022-04-07 02:05:15	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1175	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10236	对讲机-1176	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:05:15	2022-04-07 02:05:15	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1176	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10237	对讲机-1177	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:05:15	2022-04-07 02:05:15	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1177	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10238	对讲机-1178	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1178	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10239	对讲机-1179	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1179	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10240	对讲机-1180	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1180	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10241	对讲机-1181	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1181	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10242	对讲机-1182	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1182	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10243	对讲机-1183	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1183	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10244	对讲机-1184	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1184	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10245	对讲机-1185	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1185	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10246	对讲机-1186	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1186	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10247	对讲机-1187	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1187	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10248	对讲机-1188	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1188	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10249	对讲机-1189	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1189	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10250	对讲机-1190	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1190	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10251	对讲机-1191	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1191	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10252	对讲机-1192	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1192	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10253	对讲机-1193	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1193	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10254	对讲机-1194	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1194	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10255	对讲机-1195	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1195	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10256	对讲机-1196	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1196	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10257	对讲机-1197	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1197	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10258	对讲机-1198	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1198	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10259	对讲机-1199	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1199	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10260	对讲机-1200	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1200	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10261	对讲机-1201	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1201	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10262	对讲机-1202	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1202	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10263	对讲机-1203	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1203	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10264	对讲机-1204	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1204	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10265	对讲机-1205	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1205	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10266	对讲机-1206	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1206	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10267	对讲机-1207	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1207	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10268	对讲机-1208	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1208	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10269	对讲机-1209	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1209	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10270	对讲机-1210	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1210	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10271	对讲机-1211	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1211	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10272	对讲机-1212	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1212	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10273	对讲机-1213	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1213	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10274	对讲机-1214	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1214	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10275	对讲机-1215	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1215	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10276	对讲机-1216	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1216	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10277	对讲机-1217	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1217	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10278	对讲机-1218	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1218	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10279	对讲机-1219	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1219	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10280	对讲机-1220	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1220	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10281	对讲机-1221	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1221	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10282	对讲机-1222	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1222	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10283	对讲机-1223	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1223	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10284	对讲机-1224	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1224	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10285	对讲机-1225	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1225	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10286	对讲机-1226	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1226	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10287	对讲机-1227	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1227	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10288	对讲机-1228	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1228	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10289	对讲机-1229	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1229	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10290	对讲机-1230	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1230	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10291	对讲机-1231	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1231	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10292	对讲机-1232	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1232	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10293	对讲机-1233	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1233	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10294	对讲机-1234	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1234	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10295	对讲机-1235	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1235	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10296	对讲机-1236	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1236	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10297	对讲机-1237	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1237	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10298	对讲机-1238	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1238	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10299	对讲机-1239	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1239	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10300	对讲机-1240	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1240	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10301	对讲机-1241	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1241	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10302	对讲机-1242	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1242	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10303	对讲机-1243	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1243	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10304	对讲机-1244	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1244	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10305	对讲机-1245	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1245	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10306	对讲机-1246	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1246	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10307	对讲机-1247	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1247	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10308	对讲机-1248	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1248	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10309	对讲机-1249	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1249	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10310	对讲机-1250	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1250	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10311	对讲机-1251	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1251	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10312	对讲机-1252	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1252	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10313	对讲机-1253	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1253	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10314	对讲机-1254	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1254	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10315	对讲机-1255	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1255	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10316	对讲机-1256	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1256	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10317	对讲机-1257	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:06:38	2022-04-07 02:06:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1257	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10318	对讲机-1258	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1258	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10319	对讲机-1259	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1259	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10320	对讲机-1260	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1260	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10321	对讲机-1261	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1261	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10322	对讲机-1262	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1262	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10323	对讲机-1263	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1263	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10324	对讲机-1264	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1264	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10325	对讲机-1265	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1265	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10326	对讲机-1266	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1266	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10327	对讲机-1267	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1267	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10328	对讲机-1268	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1268	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10329	对讲机-1269	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1269	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10330	对讲机-1270	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1270	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10331	对讲机-1271	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1271	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10332	对讲机-1272	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1272	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10333	对讲机-1273	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1273	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10334	对讲机-1274	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1274	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10335	对讲机-1275	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1275	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10336	对讲机-1276	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1276	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10337	对讲机-1277	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1277	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10338	对讲机-1278	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1278	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10339	对讲机-1279	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1279	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10340	对讲机-1280	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1280	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10341	对讲机-1281	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1281	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10342	对讲机-1282	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1282	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10343	对讲机-1283	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1283	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10344	对讲机-1284	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1284	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10345	对讲机-1285	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1285	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10346	对讲机-1286	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1286	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10347	对讲机-1287	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1287	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10348	对讲机-1288	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1288	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10349	对讲机-1289	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1289	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10350	对讲机-1290	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1290	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10351	对讲机-1291	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1291	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10352	对讲机-1292	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1292	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10353	对讲机-1293	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1293	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10354	对讲机-1294	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1294	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10355	对讲机-1295	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1295	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10356	对讲机-1296	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1296	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10357	对讲机-1297	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1297	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10358	对讲机-1298	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1298	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10359	对讲机-1299	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1299	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10360	对讲机-1300	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1300	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10361	对讲机-1301	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1301	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10362	对讲机-1302	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1302	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10363	对讲机-1303	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1303	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10364	对讲机-1304	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1304	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10365	对讲机-1305	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1305	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10366	对讲机-1306	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1306	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10367	对讲机-1307	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1307	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10368	对讲机-1308	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1308	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10369	对讲机-1309	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1309	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10370	对讲机-1310	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1310	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10371	对讲机-1311	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1311	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10372	对讲机-1312	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1312	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10373	对讲机-1313	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1313	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10374	对讲机-1314	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1314	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10375	对讲机-1315	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1315	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10376	对讲机-1316	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1316	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10377	对讲机-1317	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1317	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10378	对讲机-1318	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1318	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10379	对讲机-1319	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1319	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10380	对讲机-1320	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1320	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10381	对讲机-1321	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1321	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10382	对讲机-1322	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1322	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10383	对讲机-1323	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1323	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10384	对讲机-1324	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1324	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10385	对讲机-1325	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1325	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10386	对讲机-1326	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1326	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10387	对讲机-1327	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1327	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10388	对讲机-1328	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1328	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10389	对讲机-1329	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1329	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10390	对讲机-1330	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1330	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10391	对讲机-1331	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1331	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10392	对讲机-1332	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1332	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10393	对讲机-1333	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1333	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10394	对讲机-1334	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1334	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10395	对讲机-1335	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1335	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10396	对讲机-1336	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1336	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10397	对讲机-1337	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1337	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10398	对讲机-1338	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1338	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10399	对讲机-1339	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1339	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10400	对讲机-1340	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1340	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10401	对讲机-1341	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1341	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10402	对讲机-1342	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1342	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10403	对讲机-1343	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1343	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10404	对讲机-1344	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1344	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10405	对讲机-1345	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1345	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10406	对讲机-1346	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1346	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10407	对讲机-1347	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1347	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10408	对讲机-1348	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1348	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10409	对讲机-1349	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1349	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10410	对讲机-1350	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1350	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10411	对讲机-1351	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1351	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10412	对讲机-1352	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1352	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10413	对讲机-1353	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1353	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10414	对讲机-1354	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1354	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10415	对讲机-1355	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1355	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10416	对讲机-1356	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1356	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10417	对讲机-1357	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1357	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10418	对讲机-1358	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1358	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10419	对讲机-1359	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1359	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10420	对讲机-1360	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1360	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10421	对讲机-1361	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1361	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10422	对讲机-1362	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1362	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10423	对讲机-1363	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1363	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10424	对讲机-1364	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1364	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10425	对讲机-1365	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1365	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10426	对讲机-1366	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1366	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10427	对讲机-1367	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1367	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10428	对讲机-1368	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1368	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10429	对讲机-1369	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1369	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10430	对讲机-1370	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1370	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10431	对讲机-1371	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1371	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10432	对讲机-1372	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1372	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10433	对讲机-1373	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1373	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10434	对讲机-1374	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1374	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10435	对讲机-1375	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1375	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10436	对讲机-1376	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1376	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10437	对讲机-1377	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1377	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10438	对讲机-1378	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1378	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10439	对讲机-1379	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1379	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10440	对讲机-1380	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1380	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10441	对讲机-1381	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1381	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10442	对讲机-1382	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1382	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10443	对讲机-1383	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1383	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10444	对讲机-1384	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1384	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10445	对讲机-1385	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1385	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10446	对讲机-1386	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1386	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10447	对讲机-1387	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1387	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10448	对讲机-1388	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1388	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10449	对讲机-1389	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1389	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10450	对讲机-1390	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1390	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10451	对讲机-1391	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1391	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10452	对讲机-1392	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1392	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10453	对讲机-1393	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1393	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10454	对讲机-1394	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1394	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10455	对讲机-1395	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1395	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10456	对讲机-1396	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1396	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10457	对讲机-1397	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1397	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10458	对讲机-1398	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1398	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10459	对讲机-1399	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1399	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10460	对讲机-1400	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1400	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10461	对讲机-1401	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1401	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10462	对讲机-1402	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1402	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10463	对讲机-1403	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1403	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10464	对讲机-1404	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:08:24	2022-04-07 02:08:24	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1404	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10465	对讲机-1405	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:09:14	2022-04-07 02:09:14	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1405	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10466	对讲机-1406	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:09:14	2022-04-07 02:09:14	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1406	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10467	对讲机-1407	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:09:14	2022-04-07 02:09:14	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1407	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10468	对讲机-1408	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:09:14	2022-04-07 02:09:14	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1408	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10469	对讲机-1409	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:09:14	2022-04-07 02:09:14	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1409	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10470	对讲机-1410	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:09:14	2022-04-07 02:09:14	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1410	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10471	对讲机-1411	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:09:14	2022-04-07 02:09:14	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1411	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10472	对讲机-1412	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:09:14	2022-04-07 02:09:14	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1412	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10473	对讲机-1413	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:09:14	2022-04-07 02:09:14	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1413	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10474	对讲机-1414	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:09:14	2022-04-07 02:09:14	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1414	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10475	对讲机-1415	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:09:14	2022-04-07 02:09:14	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1415	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10476	对讲机-1416	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:09:14	2022-04-07 02:09:14	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1416	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10477	对讲机-1417	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:09:14	2022-04-07 02:09:14	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1417	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10478	对讲机-1418	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:09:14	2022-04-07 02:09:14	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1418	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10479	对讲机-1419	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:09:14	2022-04-07 02:09:14	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1419	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10480	对讲机-1420	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:09:14	2022-04-07 02:09:14	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1420	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10481	对讲机-1421	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:09:14	2022-04-07 02:09:14	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1421	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10482	对讲机-1422	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:09:14	2022-04-07 02:09:14	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1422	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10483	对讲机-1423	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:09:14	2022-04-07 02:09:14	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1423	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10484	对讲机-1424	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:09:14	2022-04-07 02:09:14	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1424	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10485	对讲机-1425	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:09:14	2022-04-07 02:09:14	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1425	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10486	对讲机-1426	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:09:14	2022-04-07 02:09:14	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1426	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10487	对讲机-1427	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:09:14	2022-04-07 02:09:14	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1427	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10488	对讲机-1428	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:10:07	2022-04-07 02:10:07	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1428	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10489	对讲机-1429	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:10:07	2022-04-07 02:10:07	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1429	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10490	对讲机-1430	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:10:07	2022-04-07 02:10:07	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1430	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10491	对讲机-1431	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:10:07	2022-04-07 02:10:07	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1431	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10492	对讲机-1432	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:10:07	2022-04-07 02:10:07	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1432	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10493	对讲机-1433	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:10:07	2022-04-07 02:10:07	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1433	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10494	对讲机-1434	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:10:07	2022-04-07 02:10:07	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1434	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10495	对讲机-1435	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:10:38	2022-04-07 02:10:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1435	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10496	对讲机-1436	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:10:38	2022-04-07 02:10:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1436	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10497	对讲机-1437	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:10:38	2022-04-07 02:10:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1437	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10498	对讲机-1438	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:10:38	2022-04-07 02:10:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1438	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10499	对讲机-1439	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:10:38	2022-04-07 02:10:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1439	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10500	对讲机-1440	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:10:38	2022-04-07 02:10:38	\N	\N	AZH02RDH9VA1AN	\N	\N	\N	1440	\N	\N	\N	f	\N	\N		50	1	2	\N	\N	\N	\N	\N
10501	对讲机-1454	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:15:43	2022-04-07 02:15:43	\N	\N	HYTD4MA	\N	\N	\N	1454	\N	\N	\N	f	\N	\N		50	2	3	\N	\N	\N	\N	\N
10502	对讲机-1455	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:15:43	2022-04-07 02:15:43	\N	\N	HYTD4MA	\N	\N	\N	1455	\N	\N	\N	f	\N	\N		50	2	3	\N	\N	\N	\N	\N
10503	对讲机-1456	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:15:43	2022-04-07 02:15:43	\N	\N	HYTD4MA	\N	\N	\N	1456	\N	\N	\N	f	\N	\N		50	2	3	\N	\N	\N	\N	\N
10504	对讲机-1457	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:15:43	2022-04-07 02:15:43	\N	\N	HYTD4MA	\N	\N	\N	1457	\N	\N	\N	f	\N	\N		50	2	3	\N	\N	\N	\N	\N
10505	对讲机-1458	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:15:43	2022-04-07 02:15:43	\N	\N	HYTD4MA	\N	\N	\N	1458	\N	\N	\N	f	\N	\N		50	2	3	\N	\N	\N	\N	\N
10506	对讲机-1459	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:16:17	2022-04-07 02:16:17	\N	\N	HYTD4MA	\N	\N	\N	1459	\N	\N	\N	f	\N	\N		50	2	3	\N	\N	\N	\N	\N
10507	对讲机-1460	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:16:17	2022-04-07 02:16:17	\N	\N	HYTD4MA	\N	\N	\N	1460	\N	\N	\N	f	\N	\N		50	2	3	\N	\N	\N	\N	\N
10508	对讲机-1461	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:16:17	2022-04-07 02:16:17	\N	\N	HYTD4MA	\N	\N	\N	1461	\N	\N	\N	f	\N	\N		50	2	3	\N	\N	\N	\N	\N
10509	对讲机-1462	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:16:17	2022-04-07 02:16:17	\N	\N	HYTD4MA	\N	\N	\N	1462	\N	\N	\N	f	\N	\N		50	2	3	\N	\N	\N	\N	\N
10510	对讲机-1463	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:17:09	2022-04-07 02:17:09	\N	\N	HYTD4MA	\N	\N	\N	1463	\N	\N	\N	f	\N	\N		50	2	3	\N	\N	\N	\N	\N
10511	对讲机-1464	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:17:09	2022-04-07 02:17:09	\N	\N	HYTD4MA	\N	\N	\N	1464	\N	\N	\N	f	\N	\N		50	2	3	\N	\N	\N	\N	\N
10512	对讲机-1465	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:17:09	2022-04-07 02:17:09	\N	\N	HYTD4MA	\N	\N	\N	1465	\N	\N	\N	f	\N	\N		50	2	3	\N	\N	\N	\N	\N
10513	对讲机-1466	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:17:09	2022-04-07 02:17:09	\N	\N	HYTD4MA	\N	\N	\N	1466	\N	\N	\N	f	\N	\N		50	2	3	\N	\N	\N	\N	\N
10514	对讲机-1467	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:17:09	2022-04-07 02:17:09	\N	\N	HYTD4MA	\N	\N	\N	1467	\N	\N	\N	f	\N	\N		50	2	3	\N	\N	\N	\N	\N
10515	对讲机-1468	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:17:09	2022-04-07 02:17:09	\N	\N	HYTD4MA	\N	\N	\N	1468	\N	\N	\N	f	\N	\N		50	2	3	\N	\N	\N	\N	\N
10516	对讲机-1619	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:22:07	2022-04-07 02:22:07	\N	\N	HYTD4MA	\N	\N	\N	1619	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10517	对讲机-1620	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:22:07	2022-04-07 02:22:07	\N	\N	HYTD4MA	\N	\N	\N	1620	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10518	对讲机-1621	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:22:07	2022-04-07 02:22:07	\N	\N	HYTD4MA	\N	\N	\N	1621	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10519	对讲机-1622	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:22:07	2022-04-07 02:22:07	\N	\N	HYTD4MA	\N	\N	\N	1622	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10520	对讲机-1623	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:22:07	2022-04-07 02:22:07	\N	\N	HYTD4MA	\N	\N	\N	1623	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10521	对讲机-1624	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:22:07	2022-04-07 02:22:07	\N	\N	HYTD4MA	\N	\N	\N	1624	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10522	对讲机-1625	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:22:07	2022-04-07 02:22:07	\N	\N	HYTD4MA	\N	\N	\N	1625	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10523	对讲机-1626	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:22:07	2022-04-07 02:22:07	\N	\N	HYTD4MA	\N	\N	\N	1626	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10524	对讲机-1627	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:22:07	2022-04-07 02:22:07	\N	\N	HYTD4MA	\N	\N	\N	1627	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10525	对讲机-1628	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:22:07	2022-04-07 02:22:07	\N	\N	HYTD4MA	\N	\N	\N	1628	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10526	对讲机-1629	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:22:07	2022-04-07 02:22:07	\N	\N	HYTD4MA	\N	\N	\N	1629	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10527	对讲机-1630	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:22:07	2022-04-07 02:22:07	\N	\N	HYTD4MA	\N	\N	\N	1630	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10528	对讲机-1631	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:22:07	2022-04-07 02:22:07	\N	\N	HYTD4MA	\N	\N	\N	1631	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10529	对讲机-1632	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:22:07	2022-04-07 02:22:07	\N	\N	HYTD4MA	\N	\N	\N	1632	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10530	对讲机-1633	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:22:07	2022-04-07 02:22:07	\N	\N	HYTD4MA	\N	\N	\N	1633	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10531	对讲机-1634	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:23:07	2022-04-07 02:23:07	\N	\N	HYTD4MA	\N	\N	\N	1634	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10532	对讲机-1635	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:23:07	2022-04-07 02:23:07	\N	\N	HYTD4MA	\N	\N	\N	1635	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10533	对讲机-1636	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:23:07	2022-04-07 02:23:07	\N	\N	HYTD4MA	\N	\N	\N	1636	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10534	对讲机-1637	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:23:07	2022-04-07 02:23:07	\N	\N	HYTD4MA	\N	\N	\N	1637	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10535	对讲机-1638	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:23:07	2022-04-07 02:23:07	\N	\N	HYTD4MA	\N	\N	\N	1638	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10536	对讲机-1639	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:23:07	2022-04-07 02:23:07	\N	\N	HYTD4MA	\N	\N	\N	1639	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10537	对讲机-1640	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:23:07	2022-04-07 02:23:07	\N	\N	HYTD4MA	\N	\N	\N	1640	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10538	对讲机-1641	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:23:07	2022-04-07 02:23:07	\N	\N	HYTD4MA	\N	\N	\N	1641	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10539	对讲机-1642	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:23:07	2022-04-07 02:23:07	\N	\N	HYTD4MA	\N	\N	\N	1642	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10540	对讲机-1643	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:23:07	2022-04-07 02:23:07	\N	\N	HYTD4MA	\N	\N	\N	1643	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10541	对讲机-1644	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:23:48	2022-04-07 02:23:48	\N	\N	HYTD4MA	\N	\N	\N	1644	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10542	对讲机-1645	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:23:48	2022-04-07 02:23:48	\N	\N	HYTD4MA	\N	\N	\N	1645	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10543	对讲机-1646	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:23:48	2022-04-07 02:23:48	\N	\N	HYTD4MA	\N	\N	\N	1646	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10544	对讲机-1647	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:23:48	2022-04-07 02:23:48	\N	\N	HYTD4MA	\N	\N	\N	1647	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10545	对讲机-1648	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:23:48	2022-04-07 02:23:48	\N	\N	HYTD4MA	\N	\N	\N	1648	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10546	对讲机-1649	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:23:48	2022-04-07 02:23:48	\N	\N	HYTD4MA	\N	\N	\N	1649	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10547	对讲机-1650	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:23:48	2022-04-07 02:23:48	\N	\N	HYTD4MA	\N	\N	\N	1650	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10548	对讲机-1651	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:23:48	2022-04-07 02:23:48	\N	\N	HYTD4MA	\N	\N	\N	1651	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10549	对讲机-1652	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:23:48	2022-04-07 02:23:48	\N	\N	HYTD4MA	\N	\N	\N	1652	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10550	对讲机-1653	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:23:48	2022-04-07 02:23:48	\N	\N	HYTD4MA	\N	\N	\N	1653	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10551	对讲机-1654	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:23:48	2022-04-07 02:23:48	\N	\N	HYTD4MA	\N	\N	\N	1654	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10552	对讲机-1655	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:23:48	2022-04-07 02:23:48	\N	\N	HYTD4MA	\N	\N	\N	1655	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10553	对讲机-1656	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:23:48	2022-04-07 02:23:48	\N	\N	HYTD4MA	\N	\N	\N	1656	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10554	对讲机-1657	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:23:48	2022-04-07 02:23:48	\N	\N	HYTD4MA	\N	\N	\N	1657	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10555	对讲机-1658	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:23:48	2022-04-07 02:23:48	\N	\N	HYTD4MA	\N	\N	\N	1658	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10556	对讲机-1659	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:23:48	2022-04-07 02:23:48	\N	\N	HYTD4MA	\N	\N	\N	1659	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10557	对讲机-1660	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:23:48	2022-04-07 02:23:48	\N	\N	HYTD4MA	\N	\N	\N	1660	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10558	对讲机-1661	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:23:48	2022-04-07 02:23:48	\N	\N	HYTD4MA	\N	\N	\N	1661	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10559	对讲机-1662	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:23:48	2022-04-07 02:23:48	\N	\N	HYTD4MA	\N	\N	\N	1662	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10560	对讲机-1663	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:23:48	2022-04-07 02:23:48	\N	\N	HYTD4MA	\N	\N	\N	1663	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10561	对讲机-1664	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:23:48	2022-04-07 02:23:48	\N	\N	HYTD4MA	\N	\N	\N	1664	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10562	对讲机-1665	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:23:48	2022-04-07 02:23:48	\N	\N	HYTD4MA	\N	\N	\N	1665	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10563	对讲机-1666	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:23:48	2022-04-07 02:23:48	\N	\N	HYTD4MA	\N	\N	\N	1666	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10564	对讲机-1667	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:23:48	2022-04-07 02:23:48	\N	\N	HYTD4MA	\N	\N	\N	1667	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10565	对讲机-1668	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:23:48	2022-04-07 02:23:48	\N	\N	HYTD4MA	\N	\N	\N	1668	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10566	对讲机-1669	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:23:48	2022-04-07 02:23:48	\N	\N	HYTD4MA	\N	\N	\N	1669	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10567	对讲机-1670	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:23:48	2022-04-07 02:23:48	\N	\N	HYTD4MA	\N	\N	\N	1670	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10568	对讲机-1671	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:23:48	2022-04-07 02:23:48	\N	\N	HYTD4MA	\N	\N	\N	1671	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10569	对讲机-1672	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:23:48	2022-04-07 02:23:48	\N	\N	HYTD4MA	\N	\N	\N	1672	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10570	对讲机-1673	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:23:48	2022-04-07 02:23:48	\N	\N	HYTD4MA	\N	\N	\N	1673	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10571	对讲机-1674	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:24:30	2022-04-07 02:24:30	\N	\N	HYTD4MA	\N	\N	\N	1674	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10572	对讲机-1675	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:24:30	2022-04-07 02:24:30	\N	\N	HYTD4MA	\N	\N	\N	1675	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10573	对讲机-1676	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:24:30	2022-04-07 02:24:30	\N	\N	HYTD4MA	\N	\N	\N	1676	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10574	对讲机-1677	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:24:30	2022-04-07 02:24:30	\N	\N	HYTD4MA	\N	\N	\N	1677	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10575	对讲机-1678	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:24:30	2022-04-07 02:24:30	\N	\N	HYTD4MA	\N	\N	\N	1678	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10576	对讲机-1679	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:24:30	2022-04-07 02:24:30	\N	\N	HYTD4MA	\N	\N	\N	1679	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10577	对讲机-1680	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:24:30	2022-04-07 02:24:30	\N	\N	HYTD4MA	\N	\N	\N	1680	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10578	对讲机-1681	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:24:30	2022-04-07 02:24:30	\N	\N	HYTD4MA	\N	\N	\N	1681	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10579	对讲机-1682	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:24:30	2022-04-07 02:24:30	\N	\N	HYTD4MA	\N	\N	\N	1682	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10580	对讲机-1683	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:24:30	2022-04-07 02:24:30	\N	\N	HYTD4MA	\N	\N	\N	1683	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10581	对讲机-1684	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:25:04	2022-04-07 02:25:04	\N	\N	HYTD4MA	\N	\N	\N	1684	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10582	对讲机-1685	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:25:04	2022-04-07 02:25:04	\N	\N	HYTD4MA	\N	\N	\N	1685	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10583	对讲机-1686	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:25:04	2022-04-07 02:25:04	\N	\N	HYTD4MA	\N	\N	\N	1686	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10584	对讲机-1687	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:25:04	2022-04-07 02:25:04	\N	\N	HYTD4MA	\N	\N	\N	1687	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10585	对讲机-1688	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:25:04	2022-04-07 02:25:04	\N	\N	HYTD4MA	\N	\N	\N	1688	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10586	对讲机-1689	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:25:04	2022-04-07 02:25:04	\N	\N	HYTD4MA	\N	\N	\N	1689	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10587	对讲机-1690	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:25:04	2022-04-07 02:25:04	\N	\N	HYTD4MA	\N	\N	\N	1690	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10588	对讲机-1691	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:25:04	2022-04-07 02:25:04	\N	\N	HYTD4MA	\N	\N	\N	1691	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10589	对讲机-1692	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:25:04	2022-04-07 02:25:04	\N	\N	HYTD4MA	\N	\N	\N	1692	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10590	对讲机-1693	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:25:04	2022-04-07 02:25:04	\N	\N	HYTD4MA	\N	\N	\N	1693	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10591	对讲机-1694	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:25:39	2022-04-07 02:25:39	\N	\N	HYTD4MA	\N	\N	\N	1694	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10592	对讲机-1695	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:25:39	2022-04-07 02:25:39	\N	\N	HYTD4MA	\N	\N	\N	1695	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10593	对讲机-1696	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:25:39	2022-04-07 02:25:39	\N	\N	HYTD4MA	\N	\N	\N	1696	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10594	对讲机-1697	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:25:39	2022-04-07 02:25:39	\N	\N	HYTD4MA	\N	\N	\N	1697	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10595	对讲机-1698	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:25:39	2022-04-07 02:25:39	\N	\N	HYTD4MA	\N	\N	\N	1698	\N	\N	\N	f	\N	\N		50	3	5	\N	\N	\N	\N	\N
10596	对讲机-1962	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:28:27	2022-04-07 02:28:27	\N	\N	HYTD4MA	\N	\N	\N	1962	\N	\N	\N	f	\N	\N		50	6	6	\N	\N	\N	\N	\N
10597	对讲机-1963	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:28:27	2022-04-07 02:28:27	\N	\N	HYTD4MA	\N	\N	\N	1963	\N	\N	\N	f	\N	\N		50	6	6	\N	\N	\N	\N	\N
10598	对讲机-1964	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:28:27	2022-04-07 02:28:27	\N	\N	HYTD4MA	\N	\N	\N	1964	\N	\N	\N	f	\N	\N		50	6	6	\N	\N	\N	\N	\N
10599	对讲机-1965	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:28:27	2022-04-07 02:28:27	\N	\N	HYTD4MA	\N	\N	\N	1965	\N	\N	\N	f	\N	\N		50	6	6	\N	\N	\N	\N	\N
10600	对讲机-1966	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:28:27	2022-04-07 02:28:27	\N	\N	HYTD4MA	\N	\N	\N	1966	\N	\N	\N	f	\N	\N		50	6	6	\N	\N	\N	\N	\N
10601	对讲机-1967	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:28:27	2022-04-07 02:28:27	\N	\N	HYTD4MA	\N	\N	\N	1967	\N	\N	\N	f	\N	\N		50	6	6	\N	\N	\N	\N	\N
10602	对讲机-1968	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:28:27	2022-04-07 02:28:27	\N	\N	HYTD4MA	\N	\N	\N	1968	\N	\N	\N	f	\N	\N		50	6	6	\N	\N	\N	\N	\N
10603	对讲机-1969	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:28:27	2022-04-07 02:28:27	\N	\N	HYTD4MA	\N	\N	\N	1969	\N	\N	\N	f	\N	\N		50	6	6	\N	\N	\N	\N	\N
10604	对讲机-1970	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:28:27	2022-04-07 02:28:27	\N	\N	HYTD4MA	\N	\N	\N	1970	\N	\N	\N	f	\N	\N		50	6	6	\N	\N	\N	\N	\N
10605	对讲机-1971	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:28:27	2022-04-07 02:28:27	\N	\N	HYTD4MA	\N	\N	\N	1971	\N	\N	\N	f	\N	\N		50	6	6	\N	\N	\N	\N	\N
10606	对讲机-1972	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:28:27	2022-04-07 02:28:27	\N	\N	HYTD4MA	\N	\N	\N	1972	\N	\N	\N	f	\N	\N		50	6	6	\N	\N	\N	\N	\N
10607	对讲机-1973	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:28:27	2022-04-07 02:28:27	\N	\N	HYTD4MA	\N	\N	\N	1973	\N	\N	\N	f	\N	\N		50	6	6	\N	\N	\N	\N	\N
10608	对讲机-1974	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:28:27	2022-04-07 02:28:27	\N	\N	HYTD4MA	\N	\N	\N	1974	\N	\N	\N	f	\N	\N		50	6	6	\N	\N	\N	\N	\N
10609	对讲机-1975	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:28:27	2022-04-07 02:28:27	\N	\N	HYTD4MA	\N	\N	\N	1975	\N	\N	\N	f	\N	\N		50	6	6	\N	\N	\N	\N	\N
10610	对讲机-1976	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:28:27	2022-04-07 02:28:27	\N	\N	HYTD4MA	\N	\N	\N	1976	\N	\N	\N	f	\N	\N		50	6	6	\N	\N	\N	\N	\N
10611	对讲机-1977	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:28:27	2022-04-07 02:28:27	\N	\N	HYTD4MA	\N	\N	\N	1977	\N	\N	\N	f	\N	\N		50	6	6	\N	\N	\N	\N	\N
10612	对讲机-1978	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:28:27	2022-04-07 02:28:27	\N	\N	HYTD4MA	\N	\N	\N	1978	\N	\N	\N	f	\N	\N		50	6	6	\N	\N	\N	\N	\N
10613	对讲机-1979	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:28:27	2022-04-07 02:28:27	\N	\N	HYTD4MA	\N	\N	\N	1979	\N	\N	\N	f	\N	\N		50	6	6	\N	\N	\N	\N	\N
10614	对讲机-1980	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:28:27	2022-04-07 02:28:27	\N	\N	HYTD4MA	\N	\N	\N	1980	\N	\N	\N	f	\N	\N		50	6	6	\N	\N	\N	\N	\N
10615	对讲机-1981	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:28:27	2022-04-07 02:28:27	\N	\N	HYTD4MA	\N	\N	\N	1981	\N	\N	\N	f	\N	\N		50	6	6	\N	\N	\N	\N	\N
10616	对讲机-1982	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:28:27	2022-04-07 02:28:27	\N	\N	HYTD4MA	\N	\N	\N	1982	\N	\N	\N	f	\N	\N		50	6	6	\N	\N	\N	\N	\N
10617	对讲机-1983	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:28:27	2022-04-07 02:28:27	\N	\N	HYTD4MA	\N	\N	\N	1983	\N	\N	\N	f	\N	\N		50	6	6	\N	\N	\N	\N	\N
10618	对讲机-1984	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:28:27	2022-04-07 02:28:27	\N	\N	HYTD4MA	\N	\N	\N	1984	\N	\N	\N	f	\N	\N		50	6	6	\N	\N	\N	\N	\N
10619	对讲机-1985	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:28:27	2022-04-07 02:28:27	\N	\N	HYTD4MA	\N	\N	\N	1985	\N	\N	\N	f	\N	\N		50	6	6	\N	\N	\N	\N	\N
10620	对讲机-1986	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:29:13	2022-04-07 02:29:13	\N	\N	HYTD4MA	\N	\N	\N	1986	\N	\N	\N	f	\N	\N		50	6	6	\N	\N	\N	\N	\N
10621	对讲机-1987	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:29:13	2022-04-07 02:29:13	\N	\N	HYTD4MA	\N	\N	\N	1987	\N	\N	\N	f	\N	\N		50	6	6	\N	\N	\N	\N	\N
10622	对讲机-1988	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:29:13	2022-04-07 02:29:13	\N	\N	HYTD4MA	\N	\N	\N	1988	\N	\N	\N	f	\N	\N		50	6	6	\N	\N	\N	\N	\N
10623	对讲机-1989	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:29:13	2022-04-07 02:29:13	\N	\N	HYTD4MA	\N	\N	\N	1989	\N	\N	\N	f	\N	\N		50	6	6	\N	\N	\N	\N	\N
10624	对讲机-1990	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:29:13	2022-04-07 02:29:13	\N	\N	HYTD4MA	\N	\N	\N	1990	\N	\N	\N	f	\N	\N		50	6	6	\N	\N	\N	\N	\N
10625	对讲机-1991	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:29:13	2022-04-07 02:29:13	\N	\N	HYTD4MA	\N	\N	\N	1991	\N	\N	\N	f	\N	\N		50	6	6	\N	\N	\N	\N	\N
10626	对讲机-1992	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:29:13	2022-04-07 02:29:13	\N	\N	HYTD4MA	\N	\N	\N	1992	\N	\N	\N	f	\N	\N		50	6	6	\N	\N	\N	\N	\N
10627	对讲机-1993	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:29:13	2022-04-07 02:29:13	\N	\N	HYTD4MA	\N	\N	\N	1993	\N	\N	\N	f	\N	\N		50	6	6	\N	\N	\N	\N	\N
10628	对讲机-1994	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:29:13	2022-04-07 02:29:13	\N	\N	HYTD4MA	\N	\N	\N	1994	\N	\N	\N	f	\N	\N		50	6	6	\N	\N	\N	\N	\N
10629	对讲机-1995	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:29:13	2022-04-07 02:29:13	\N	\N	HYTD4MA	\N	\N	\N	1995	\N	\N	\N	f	\N	\N		50	6	6	\N	\N	\N	\N	\N
10630	对讲机-1996	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:29:53	2022-04-07 02:29:53	\N	\N	HYTD4MA	\N	\N	\N	1996	\N	\N	\N	f	\N	\N		50	6	6	\N	\N	\N	\N	\N
10631	对讲机-1997	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:29:53	2022-04-07 02:29:53	\N	\N	HYTD4MA	\N	\N	\N	1997	\N	\N	\N	f	\N	\N		50	6	6	\N	\N	\N	\N	\N
10632	对讲机-1998	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:29:53	2022-04-07 02:29:53	\N	\N	HYTD4MA	\N	\N	\N	1998	\N	\N	\N	f	\N	\N		50	6	6	\N	\N	\N	\N	\N
10633	对讲机-1999	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	1	2022-04-07 02:29:53	2022-04-07 02:29:53	\N	\N	HYTD4MA	\N	\N	\N	1999	\N	\N	\N	f	\N	\N		50	6	6	\N	\N	\N	\N	\N
10710	对讲机-00000001	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2022-10-28 05:17:06	2022-11-22 06:28:21	\N	\N	LSTD4MA22090021	\N	\N	\N	00000001	\N	\N	\N	f	\N	\N		50	16	88	\N	\N	\N	\N	\N
10711	对讲机-0000001	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2022-10-28 06:30:50	2022-10-28 06:30:50	\N	\N	1	\N	\N	\N	0000001	\N	\N	\N	f	\N	\N		50	5	9	\N	\N	\N	\N	\N
10716	对讲机-00000002	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2022-10-28 14:10:35	2022-11-22 06:28:17	\N	\N	LSTD4MA22090045	\N	\N	\N	00000002	\N	\N	\N	f	\N	\N		50	16	88	\N	\N	\N	\N	\N
10753	对讲机-3001	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2022-11-16 01:51:13	2022-11-16 01:51:13	\N	\N		\N	\N	\N	3001	\N	\N	\N	f	\N	\N		50	17	94	\N	\N	\N	\N	\N
10754	对讲机-3002	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2022-11-16 01:54:13	2022-11-16 01:54:13	\N	\N		\N	\N	\N	3002	\N	\N	\N	f	\N	\N		50	17	94	\N	\N	\N	\N	\N
10755	对讲机-3003	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2022-11-16 01:54:13	2022-11-16 01:54:13	\N	\N		\N	\N	\N	3003	\N	\N	\N	f	\N	\N		50	17	94	\N	\N	\N	\N	\N
10756	对讲机-3004	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2022-11-16 01:54:13	2022-11-16 01:54:13	\N	\N		\N	\N	\N	3004	\N	\N	\N	f	\N	\N		50	17	94	\N	\N	\N	\N	\N
10757	对讲机-3005	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2022-11-16 01:54:13	2022-11-16 01:54:13	\N	\N		\N	\N	\N	3005	\N	\N	\N	f	\N	\N		50	17	94	\N	\N	\N	\N	\N
10758	对讲机-3006	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2022-11-16 01:54:13	2022-11-16 01:54:13	\N	\N		\N	\N	\N	3006	\N	\N	\N	f	\N	\N		50	17	94	\N	\N	\N	\N	\N
10759	对讲机-3007	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2022-11-16 01:54:13	2022-11-16 01:54:13	\N	\N		\N	\N	\N	3007	\N	\N	\N	f	\N	\N		50	17	94	\N	\N	\N	\N	\N
10760	对讲机-3008	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2022-11-16 01:54:13	2022-11-16 01:54:13	\N	\N		\N	\N	\N	3008	\N	\N	\N	f	\N	\N		50	17	94	\N	\N	\N	\N	\N
10761	对讲机-3009	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2022-11-16 01:54:13	2022-11-16 01:54:13	\N	\N		\N	\N	\N	3009	\N	\N	\N	f	\N	\N		50	17	94	\N	\N	\N	\N	\N
10762	对讲机-3010	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2022-11-16 01:54:13	2022-11-16 01:54:13	\N	\N		\N	\N	\N	3010	\N	\N	\N	f	\N	\N		50	17	94	\N	\N	\N	\N	\N
10763	对讲机-3011	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2022-11-16 01:54:35	2022-11-16 01:54:35	\N	\N		\N	\N	\N	3011	\N	\N	\N	f	\N	\N		50	17	94	\N	\N	\N	\N	\N
10764	对讲机-3012	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2022-11-16 01:54:35	2022-11-16 01:54:35	\N	\N		\N	\N	\N	3012	\N	\N	\N	f	\N	\N		50	17	94	\N	\N	\N	\N	\N
10765	对讲机-3013	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2022-11-16 01:54:35	2022-11-16 01:54:35	\N	\N		\N	\N	\N	3013	\N	\N	\N	f	\N	\N		50	17	94	\N	\N	\N	\N	\N
10766	对讲机-3014	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2022-11-16 01:54:35	2022-11-16 01:54:35	\N	\N		\N	\N	\N	3014	\N	\N	\N	f	\N	\N		50	17	94	\N	\N	\N	\N	\N
10767	对讲机-3015	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2022-11-16 01:54:35	2022-11-16 01:54:35	\N	\N		\N	\N	\N	3015	\N	\N	\N	f	\N	\N		50	17	94	\N	\N	\N	\N	\N
10768	对讲机-3016	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2022-11-16 01:54:35	2022-11-16 01:54:35	\N	\N		\N	\N	\N	3016	\N	\N	\N	f	\N	\N		50	17	94	\N	\N	\N	\N	\N
10769	对讲机-3017	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2022-11-16 01:54:35	2022-11-16 01:54:35	\N	\N		\N	\N	\N	3017	\N	\N	\N	f	\N	\N		50	17	94	\N	\N	\N	\N	\N
10770	对讲机-3018	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2022-11-16 01:54:35	2022-11-16 01:54:35	\N	\N		\N	\N	\N	3018	\N	\N	\N	f	\N	\N		50	17	94	\N	\N	\N	\N	\N
10771	对讲机-3019	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2022-11-16 01:54:35	2022-11-16 01:54:35	\N	\N		\N	\N	\N	3019	\N	\N	\N	f	\N	\N		50	17	94	\N	\N	\N	\N	\N
10772	对讲机-3020	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2022-11-16 01:54:35	2022-11-16 01:54:35	\N	\N		\N	\N	\N	3020	\N	\N	\N	f	\N	\N		50	17	94	\N	\N	\N	\N	\N
10773	对讲机-3021	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2022-11-16 01:54:35	2022-11-16 01:54:35	\N	\N		\N	\N	\N	3021	\N	\N	\N	f	\N	\N		50	17	94	\N	\N	\N	\N	\N
10774	对讲机-3022	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2022-11-16 01:54:35	2022-11-16 01:54:35	\N	\N		\N	\N	\N	3022	\N	\N	\N	f	\N	\N		50	17	94	\N	\N	\N	\N	\N
10775	对讲机-3023	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2022-11-16 01:54:35	2022-11-16 01:54:35	\N	\N		\N	\N	\N	3023	\N	\N	\N	f	\N	\N		50	17	94	\N	\N	\N	\N	\N
10776	对讲机-3024	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2022-11-16 01:54:35	2022-11-16 01:54:35	\N	\N		\N	\N	\N	3024	\N	\N	\N	f	\N	\N		50	17	94	\N	\N	\N	\N	\N
10777	对讲机-3025	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2022-11-16 01:54:35	2022-11-16 01:54:35	\N	\N		\N	\N	\N	3025	\N	\N	\N	f	\N	\N		50	17	94	\N	\N	\N	\N	\N
10778	对讲机-3026	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2022-11-16 01:54:35	2022-11-16 01:54:35	\N	\N		\N	\N	\N	3026	\N	\N	\N	f	\N	\N		50	17	94	\N	\N	\N	\N	\N
10779	对讲机-3027	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2022-11-16 01:54:35	2022-11-16 01:54:35	\N	\N		\N	\N	\N	3027	\N	\N	\N	f	\N	\N		50	17	94	\N	\N	\N	\N	\N
10780	对讲机-3028	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2022-11-16 01:54:35	2022-11-16 01:54:35	\N	\N		\N	\N	\N	3028	\N	\N	\N	f	\N	\N		50	17	94	\N	\N	\N	\N	\N
10781	对讲机-3029	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2022-11-16 01:54:35	2022-11-16 01:54:35	\N	\N		\N	\N	\N	3029	\N	\N	\N	f	\N	\N		50	17	94	\N	\N	\N	\N	\N
10782	对讲机-3030	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2022-11-16 01:54:35	2022-11-16 01:54:35	\N	\N		\N	\N	\N	3030	\N	\N	\N	f	\N	\N		50	17	94	\N	\N	\N	\N	\N
10783	对讲机-00000005	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2022-11-22 06:17:52	2022-11-22 06:28:14	\N	\N	LSTD4MA22090036	\N	\N	\N	00000005	\N	\N	\N	f	\N	\N		50	16	88	\N	\N	\N	\N	\N
10784	对讲机-00000003	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2022-11-22 06:19:19	2022-11-22 06:28:11	\N	\N	LSTD4MA22090027	\N	\N	\N	00000003	\N	\N	\N	f	\N	\N		50	16	88	\N	\N	\N	\N	\N
10787	对讲机-00000006	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2022-11-22 06:26:17	2022-11-22 06:28:05	\N	\N	LSTD4MA22090038	\N	\N	\N	00000006	\N	\N	\N	f	\N	\N		50	16	88	\N	\N	\N	\N	\N
10789	对讲机-00000008	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2022-11-23 02:01:54	2022-11-23 02:02:01	\N	\N	LSTD4MA22090034	\N	\N	\N	00000008	\N	\N	\N	f	\N	\N		50	16	88	\N	\N	\N	\N	\N
10790	对讲机-00000004	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2022-11-23 03:11:01	2022-11-23 03:11:06	\N	\N	LSTD4MA22090021	\N	\N	\N	00000004	\N	\N	\N	f	\N	\N		50	16	88	\N	\N	\N	\N	\N
10792	对讲机-00000191	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2023-01-13 06:56:57	2023-01-13 06:56:57	\N	\N	LSTD4MA22090039	\N	\N	\N	00000191	\N	\N	\N	f	\N	\N		50	19	101	\N	\N	\N	\N	\N
10793	对讲机-00000192	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2023-01-13 06:58:11	2023-01-13 06:58:11	\N	\N	LSTD4MA22090005	\N	\N	\N	00000192	\N	\N	\N	f	\N	\N		50	19	101	\N	\N	\N	\N	\N
10794	对讲机-00000193	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2023-01-13 06:58:57	2023-01-13 06:58:57	\N	\N	LSTD4MA22090016	\N	\N	\N	00000193	\N	\N	\N	f	\N	\N		50	19	101	\N	\N	\N	\N	\N
10796	对讲机-1600000007	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2023-01-13 07:58:16	2023-01-13 07:58:16	\N	\N		\N	\N	\N	1600000007	\N	\N	\N	f	\N	\N		50	16	88	\N	\N	\N	\N	\N
10797	对讲机-1600000001	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2023-02-01 06:20:29	2023-02-01 06:20:29	\N	\N	12	\N	\N	\N	1600000001	\N	\N	\N	f	\N	\N		50	16	88	\N	\N	\N	\N	\N
10798	对讲机-1600008	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2023-02-01 06:21:34	2023-02-01 06:21:34	\N	\N	1212	\N	\N	\N	1600008	\N	\N	\N	f	\N	\N		50	16	88	\N	\N	\N	\N	\N
10799	对讲机-1600000021	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2023-03-08 06:08:46	2023-03-08 06:08:46	\N	\N	LSTD4MA23020025	\N	\N	\N	1600000021	\N	\N	\N	f	\N	\N		50	16	88	\N	\N	\N	\N	\N
10800	对讲机-1600000022	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2023-03-08 06:09:08	2023-03-08 06:09:08	\N	\N	LSTD4MA23020028	\N	\N	\N	1600000022	\N	\N	\N	f	\N	\N		50	16	88	\N	\N	\N	\N	\N
10801	对讲机-1600000099	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2023-05-05 08:21:57	2023-05-05 08:21:57	\N	\N	LSTD4MA22070001	\N	\N	\N	1600000099	\N	\N	\N	f	\N	\N		50	16	88	\N	\N	\N	\N	\N
10802	对讲机-1600000079	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2023-05-08 03:37:51	2023-05-08 03:37:51	\N	\N	kn	\N	\N	\N	1600000079	\N	\N	\N	f	\N	\N		50	16	88	\N	\N	\N	\N	\N
10803	对讲机-1600000003	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2023-05-08 05:45:07	2023-05-08 05:45:07	\N	\N		\N	\N	\N	1600000003	\N	\N	\N	f	\N	\N		50	16	88	\N	\N	\N	\N	\N
10804	对讲机-1600000002	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2023-05-16 05:53:34	2023-05-16 05:53:34	\N	\N	3232303930303239	\N	\N	\N	1600000002	\N	\N	\N	f	\N	\N		50	25	88	\N	\N	\N	\N	\N
10805	对讲机-1600000002	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2023-05-16 05:53:34	2023-05-16 05:53:34	\N	\N	3232303930303238	\N	\N	\N	1600000002	\N	\N	\N	f	\N	\N		50	25	88	\N	\N	\N	\N	\N
10806	对讲机-252121	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2023-08-18 11:03:01	2023-08-18 11:03:01	\N	\N	121212	\N	\N	\N	252121	\N	\N	\N	f	\N	\N		50	25	103	\N	\N	\N	\N	\N
10817	对讲机-160042	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2024-07-26 15:58:46	2024-07-26 15:58:46	\N	\N	LSTD4MA22090042	\N	\N	\N	160042	\N	\N	\N	f	\N	\N		50	16	110	\N	\N	\N	\N	\N
10823	对讲机-35434343	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2024-05-29 10:18:00	2024-05-29 10:18:00	\N	\N	1323	\N	\N	\N	35434343	\N	\N	\N	f	\N	\N		50	35	433	\N	\N	\N	\N	\N
10824	对讲机-351001	对讲机	offline	\N	\N	\N	\N	\N	\N	\N	\N	2	2024-05-29 10:56:45	2024-05-29 10:56:45	\N	\N	LSTD4MA23050005	\N	\N	\N	351001	\N	\N	\N	f	\N	\N		50	35	433	\N	\N	\N	\N	\N
10825	smoke dev	HYGCT6P	normal	radio	lab	\N	\N	\N	\N	\N	\N	\N	2026-04-14 08:46:41.089013	2026-04-14 08:46:41.097243	\N	\N	\N	SMOKE-1776127600	\N	\N	\N	\N	\N	\N	t	\N	\N	\N	50	\N	\N	\N	\N	\N	\N	\N
10826	smoke dev	HYGCT6P	normal	radio	lab	\N	\N	\N	\N	\N	\N	\N	2026-04-14 08:47:37.140407	2026-04-14 08:47:37.147892	\N	\N	\N	SMOKE-1776127656	\N	\N	\N	\N	\N	\N	t	\N	\N	\N	50	\N	\N	\N	\N	\N	\N	\N
10827	fake drv	HYGCT6P	online	radio	driver-smoke	\N	\N	\N	\N	\N	\N	\N	2026-04-14 08:52:36.459239	2026-04-14 08:52:36.546914	\N	\N	\N	SMOKE-DRV-1776127956	\N	\N	\N	\N	\N	\N	t	1776127956	\N	\N	50	\N	\N	\N	\N	\N	\N	\N
10828	fake drv	HYGCT6P	online	radio	driver-smoke	\N	\N	\N	\N	\N	\N	\N	2026-04-14 09:13:20.512245	2026-04-14 09:13:20.627017	\N	\N	SN12345	SMOKE-DRV-1776129200	\N	\N	\N	\N	\N	\N	t	1776129200	\N	\N	50	\N	\N	\N	\N	\N	\N	\N
10829	fake drv	HYGCT6P	online	radio	driver-smoke	\N	\N	\N	\N	\N	\N	\N	2026-04-14 11:13:20.628709	2026-04-14 11:13:20.73756	\N	\N	SN12345	SMOKE-DRV-1776136400	\N	\N	\N	\N	\N	\N	t	1776136400	\N	\N	50	\N	\N	\N	\N	\N	\N	\N
10830	fake drv	HYGCT6P	online	radio	driver-smoke	\N	\N	\N	\N	\N	\N	\N	2026-04-14 11:13:44.390673	2026-04-14 11:13:44.49024	\N	\N	SN12345	SMOKE-DRV-1776136424	\N	\N	\N	\N	\N	\N	t	1776136424	\N	\N	50	\N	\N	\N	\N	\N	\N	\N
862	物业从站3# *	信道机	online	0	消防控制室总机房1#机柜	\N	\N	\N	\N	\N	\N	1	2022-09-30 03:20:26	2026-04-14 12:06:22.237743	\N	2021	SLR5300	aaf568b9c5644ff181380f10eb5306c7	192.168.1.66	\N	63	消防控制室总机房1#机柜	0	0	f	1665304000	0	0	50	1	2	63	[7, 2, 8]	\N	\N	\N
10831	fake drv	HYGCT6P	online	radio	driver-smoke	\N	\N	\N	\N	\N	\N	\N	2026-04-14 11:19:16.502497	2026-04-14 11:19:16.61675	\N	\N	SN12345	SMOKE-DRV-1776136756	\N	\N	\N	\N	\N	\N	t	1776136756	\N	\N	50	\N	\N	\N	\N	\N	\N	\N
2009	DMR数字智能信道机 350MHz 25W -2	信道机	online		消防控制室总机房 4#机柜	\N	\N	\N	\N	\N	\N	57	2022-09-13 09:20:35	2026-04-14 12:08:24.135417	2026-04-14 12:08:24.134852	\N	AZR10QBGANQ2AN	9680a5cfb3c4456ebe02fa6860b16ac8	192.168.1.3	\N	2	消防控制室总机房 4#机柜			f	1666774046			50	1	80	\N	\N	\N	\N	\N
10832	fake drv	HYGCT6P	online	radio	driver-smoke	\N	\N	\N	\N	\N	\N	\N	2026-04-14 12:36:06.349275	2026-04-14 12:36:06.404351	\N	\N	SN12345	SMOKE-DRV-1776141366	\N	\N	\N	\N	\N	\N	t	1776141366	\N	\N	50	1	\N	\N	\N	\N	\N	\N
10833	fake drv	HYGCT6P	offline	radio	driver-smoke	\N	\N	\N	\N	\N	\N	\N	2026-04-14 13:55:39.867277	2026-04-14 13:55:39.867278	\N	\N	\N	SMOKE-DRV-1776146139	\N	\N	\N	\N	\N	\N	f	\N	\N	\N	50	1	\N	\N	\N	\N	\N	\N
10834	fake drv	HYGCT6P	online	radio	driver-smoke	\N	\N	\N	\N	\N	\N	\N	2026-04-14 15:30:07.427012	2026-04-14 15:30:07.610829	\N	\N	SN12345	SMOKE-DRV-1776151807	\N	\N	\N	\N	\N	\N	t	1776151807	\N	\N	50	1	\N	\N	\N	\N	\N	\N
\.


--
-- Data for Name: driver_alarm_codes; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.driver_alarm_codes (id, driver_id, code, name, level, description) FROM stdin;
1	1	V_GJZT_WDGJ	温度告警	\N	\N
2	1	V_GJZT_ZBGJ	驻波告警	\N	\N
3	2	V_GJZT_WDGJ	温度告警	\N	\N
4	2	V_GJZT_ZBGJ	驻波告警	\N	\N
5	3	V_GJZT_WDGJ	温度告警	\N	\N
6	3	V_GJZT_ZBGJ	驻波告警	\N	\N
7	4	V_GJZT_WDGJ	温度告警	\N	\N
8	4	V_GJZT_ZBGJ	驻波告警	\N	\N
9	5	MT_GJZT_WDGJ	温度告警	\N	\N
10	5	MT_GJZT_FAN	风扇告警	\N	\N
11	5	MT_GJZT_DD	掉电警告	\N	\N
12	5	MT_GJZT_ZB	驻波告警	\N	\N
13	5	MT_GJZT_FGX	发射功率下限告警	\N	\N
14	5	MT_GJZT_GDX	功放电压下限告警	\N	\N
15	5	MT_GJZT_GDS	功放电压上限告警	\N	\N
16	6	C_GJZT_MZGZ	模组故障	\N	\N
17	6	C_GJZT_GW	过温	\N	\N
18	6	C_GJZT_ZB	驻波	\N	\N
19	6	C_GJZT_WLFWQ	未连接服务端	\N	\N
20	6	C_GJZT_WKDK	网口断开	\N	\N
21	6	C_GJZT_GDK0	光口1断开	\N	\N
22	6	C_GJZT_GDK1	光口2断开	\N	\N
23	6	C_GJZT_YDXXSC	远端下行输出过功率	\N	\N
24	6	C_GJZT_YDXXALC	远端下行功放ALC	\N	\N
25	6	C_GJZT_JDSXSC	上行ALC告警	\N	\N
26	6	C_GJZT_SZMKGJ	数字模块告警	\N	\N
27	6	C_GJZT_XXSCQGLGJ	下行输出欠功率告警	\N	\N
28	7	C_GJZT_MZGZ	模组故障	\N	\N
29	7	C_GJZT_GW	过温	\N	\N
30	7	C_GJZT_ZB	驻波	\N	\N
31	7	C_GJZT_WLFWQ	未连接服务端	\N	\N
32	7	C_GJZT_WKDK	网口断开	\N	\N
33	7	C_GJZT_GDK0	光口0断开	\N	\N
34	7	C_GJZT_GDK1	光口1断开	\N	\N
35	7	C_GJZT_GDK2	光口2断开	\N	\N
36	7	C_GJZT_GDK3	光口3断开	\N	\N
37	7	C_GJZT_JDSXSC	近端上行输出过功率	\N	\N
38	7	C_GJZT_JDXXALC	近端下行ALC	\N	\N
39	7	C_GJZT_JDXXSR	近端下行输入过功率	\N	\N
40	7	C_GJZT_SZMKGJ	数字模块告警	\N	\N
41	8	MNB_GJZT_JDSWG	收无光	\N	\N
42	8	MNB_GJZT_JDFWG	发无光	\N	\N
43	8	MNB_GJZT_YDZB	下行驻波比告警	\N	\N
44	8	MNB_GJZT_YDXXSCQGL	下行输出欠功率告警	\N	\N
45	8	MNB_GJZT_YDXXALC	下行ALC告警	\N	\N
46	8	MNB_GJZT_YDSXALC	上行ALC告警	\N	\N
47	8	MNB_GJZT_YDSWG	收无光告警	\N	\N
48	8	MNB_GJZT_YDFWG	发无光告警	\N	\N
49	9	MNB_GJZT_JDSXSCGGL	上行输出过功率告警	\N	\N
50	9	MNB_GJZT_JDXXSRGGL	下行输入过功率告警	\N	\N
51	9	MNB_GJZT_JDSWG	收无光告警	\N	\N
52	9	MNB_GJZT_JDFWG	发无光告警	\N	\N
53	9	MNB_GJZT_JDFWQSL	服务器失联告警	\N	\N
54	9	MNB_GJZT_JDZCMKTXGZ	主从模块通信故障告警	\N	\N
55	9	MNB_GJZT_YDGFGW	功放过温告警	\N	\N
56	9	MNB_GJZT_YDZB	下行驻波比告警	\N	\N
57	9	MNB_GJZT_YDXXSCGGL	下行输出过功率告警	\N	\N
58	9	MNB_GJZT_YDSWG	收无光告警	\N	\N
59	9	MNB_GJZT_YDFWG	发无光告警	\N	\N
\.


--
-- Data for Name: driver_params; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.driver_params (id, driver_id, param_code, param_name, val_type, val_scope, def_value, unit, power_rw, param_type) FROM stdin;
1	1	V_SBPD	设备频段	3	V_SBPD	0	MHz	R	1
2	1	V_SXPL	上行频率	4	\N	0	MHz	R	1
3	1	V_XXPL	下行频率	4	\N	0	MHz	R	1
4	1	V_FSGL	发射功率	3	DEV_PARAM_FSGL	\N	\N	R	1
5	1	V_XDLX	信道类型	3	DEV_PARAM_XDLX	\N	\N	R	1
6	1	V_XYLX	协议类型	3	DEV_PARAM_XYLX	\N	\N	R	1
7	1	V_SM	色码	4	1,15	\N	\N	R	1
8	1	V_XDDK	信道带宽	3	DEV_PARAM_XDDK	\N	Hz	R	1
9	1	V_JSYYLX	接收亚音类型	3	DEV_PARAM_YYLX	\N	\N	R	1
10	1	V_JSYYZ	接收亚音值	3	DEV_PARAM_YYZ	\N	\N	R	1
11	1	V_FSYYLX	发射亚音类型	3	DEV_PARAM_YYLX	\N	\N	R	1
12	1	V_FSYYZ	发射亚音值	3	DEV_PARAM_YYZ	\N	\N	R	1
13	1	V_ZBB	驻波比	4	DEV_PARAM_ZBB	0	\N	R	1
14	1	V_ZBBGJMX	驻波比告警门限	1	0,30	1	\N	RW	1
15	2	V_SBPD	设备频段	3	V_SBPD	0	MHz	R	1
16	2	V_SXPL	上行频率	4	\N	0	MHz	R	1
17	2	V_XXPL	下行频率	4	\N	0	MHz	R	1
18	2	V_FSGL	发射功率	3	DEV_PARAM_FSGL	\N	\N	R	1
19	2	V_XDLX	信道类型	3	DEV_PARAM_XDLX	\N	\N	R	1
20	2	V_XYLX	协议类型	3	DEV_PARAM_XYLX	\N	\N	R	1
21	2	V_SM	色码	4	1,15	\N	\N	R	1
22	2	V_XDDK	信道带宽	3	DEV_PARAM_XDDK	\N	Hz	R	1
23	2	V_JSYYLX	接收亚音类型	3	DEV_PARAM_YYLX	\N	\N	R	1
24	2	V_JSYYZ	接收亚音值	3	DEV_PARAM_YYZ	\N	\N	R	1
25	2	V_FSYYLX	发射亚音类型	3	DEV_PARAM_YYLX	\N	\N	R	1
26	2	V_FSYYZ	发射亚音值	3	DEV_PARAM_YYZ	\N	\N	R	1
27	2	V_ZBB	驻波比	4	DEV_PARAM_ZBB	0	\N	R	1
28	2	V_ZBBGJMX	驻波比告警门限	1	0,30	1	\N	RW	1
29	3	V_SBPD	设备频段	3	V_SBPD	0	MHz	R	1
30	3	V_SXPL	上行频率	4	\N	0	MHz	R	1
31	3	V_XXPL	下行频率	4	\N	0	MHz	R	1
32	3	V_FSGL	发射功率	3	DEV_PARAM_FSGL	\N	\N	R	1
33	3	V_XDLX	信道类型	3	DEV_PARAM_XDLX	\N	\N	R	1
34	3	V_XYLX	协议类型	3	DEV_PARAM_XYLX	\N	\N	R	1
35	3	V_SM	色码	4	1,15	\N	\N	R	1
36	3	V_XDDK	信道带宽	3	DEV_PARAM_XDDK	\N	Hz	R	1
37	3	V_JSYYLX	接收亚音类型	3	DEV_PARAM_YYLX	\N	\N	R	1
38	3	V_JSYYZ	接收亚音值	3	DEV_PARAM_YYZ	\N	\N	R	1
39	3	V_FSYYLX	发射亚音类型	3	DEV_PARAM_YYLX	\N	\N	R	1
40	3	V_FSYYZ	发射亚音值	3	DEV_PARAM_YYZ	\N	\N	R	1
41	3	V_ZBB	驻波比	4	DEV_PARAM_ZBB	0	\N	R	1
42	3	V_ZBBGJMX	驻波比告警门限	1	0,30	1	\N	RW	1
43	4	V_SBPD	设备频段	3	V_SBPD	0	MHz	R	1
44	4	V_SXPL	上行频率	4	\N	0	MHz	R	1
45	4	V_XXPL	下行频率	4	\N	0	MHz	R	1
46	4	V_FSGL	发射功率	3	DEV_PARAM_FSGL	\N	\N	R	1
47	4	V_XDLX	信道类型	3	DEV_PARAM_XDLX	\N	\N	R	1
48	4	V_XYLX	协议类型	3	DEV_PARAM_XYLX	\N	\N	R	1
49	4	V_SM	色码	4	1,15	\N	\N	R	1
50	4	V_XDDK	信道带宽	3	DEV_PARAM_XDDK	\N	Hz	R	1
51	4	V_JSYYLX	接收亚音类型	3	DEV_PARAM_YYLX	\N	\N	R	1
52	4	V_JSYYZ	接收亚音值	3	DEV_PARAM_YYZ	\N	\N	R	1
53	4	V_FSYYLX	发射亚音类型	3	DEV_PARAM_YYLX	\N	\N	R	1
54	4	V_FSYYZ	发射亚音值	3	DEV_PARAM_YYZ	\N	\N	R	1
55	4	V_ZBB	驻波比	4	DEV_PARAM_ZBB	0	\N	R	1
56	4	V_ZBBGJMX	驻波比告警门限	1	0,30	1	\N	RW	1
57	5	MT_JSPL	接受频率	1	0,1000000000	0	HZ	R	1
58	5	MT_FSPL	发送频率	1	0,1000000000	0	HZ	R	1
59	6	C_YDSXSJ	上行ATT衰减	1	0,30	0	\N	RW	1
60	6	C_YDXXSJ	下行ATT衰减	1	0,30	0	\N	RW	1
61	6	C_YDSXSPKG	上行射频开关	2	\N	0	\N	RW	1
62	6	C_YDXXSPKG	下行射频开关	2	\N	0	\N	RW	1
63	6	C_GSGL1	光收功率1	4	-16,6	0	\N	R	1
64	6	C_GSGL2	光收功率2	4	-16,6	0	\N	R	1
65	6	C_GFGL1	光发功率1	4	-16,6	0	\N	R	1
66	6	C_GFGL2	光发功率2	4	-16,6	0	\N	R	1
67	6	C_YDSBWD	设备温度	4	1,100	30	\N	R	1
68	6	C_YDSCZBB	功放驻波比	4	0,20	0	\N	R	1
69	6	C_YDXXSRGL	下行输出功率	4	0,40	1	\N	R	1
70	6	C_YDSXJZGMX	上行静噪高门限	1	\N	0	\N	RW	1
71	6	C_YDSXJZDMX	上行静噪低门限	1	\N	0	\N	RW	1
72	6	C_YDZBBMX	驻波比告警门限	1	\N	0	\N	RW	1
73	6	C_YDXXSCQGLMX	下行输出功率欠功率门限	1	\N	0	\N	RW	1
74	6	C_GJSN_MZGZ	模组故障	2	\N	0	\N	RW	2
75	6	C_GJSN_YDXXSC	远端下行输出过功率	2	\N	0	\N	RW	2
76	6	C_GJSN_ZB	驻波比告警使能	2	\N	0	\N	RW	2
77	6	C_GJSN_GW	过温	2	\N	0	\N	RW	2
78	6	C_GJSN_YDXXALC	远端下行功放ALC	2	\N	0	\N	RW	2
79	6	C_GJSN_WLFWQ	未连接服务端	2	\N	0	\N	RW	2
80	6	C_GJSN_GDK0	光口1告警	2	\N	0	\N	RW	2
81	6	C_GJSN_GDK1	光口2告警	2	\N	0	\N	RW	2
82	6	C_GJSN_JDSXSC	上行ALC告警	2	\N	0	\N	RW	2
83	6	C_GJSN_SZMKGJ	数字模块告警	2	\N	0	\N	RW	2
84	6	C_GJSN_XXSCQGLGJ	下行输出欠功率告警	2	\N	0	\N	RW	2
85	7	C_JDXXSJ	上行ATT衰减	1	0,25	1	\N	RW	1
86	7	C_JDSXSJ	下行ATT衰减	1	0,25	1	\N	RW	1
87	7	C_JDXXSRGL	近端下行输入功率	4	-20,0	\N	\N	R	1
88	7	C_JDSXSCGL	近端上行输出功率	4	-20,0	0	\N	R	1
89	7	C_GSGL1	光收功率1	4	-16,6	0	\N	R	1
90	7	C_GSGL2	光收功率2	4	-16,6	0	\N	R	1
91	7	C_GSGL3	光收功率3	4	-16,6	0	\N	R	1
92	7	C_GSGL4	光收功率4	4	-16,6	0	\N	R	1
93	7	C_GFGL1	光发功率1	4	-16,6	0	\N	R	1
94	7	C_GFGL2	光发功率2	4	-16,6	0	\N	R	1
95	7	C_GFGL3	光发功率3	4	-16,6	0	\N	R	1
96	7	C_GFGL4	光发功率4	4	-16,6	0	\N	R	1
97	7	C_SYCL1	时延测量1	4	\N	0	\N	R	1
98	7	C_SYCL2	时延测量2	4	\N	0	\N	R	1
99	7	C_SYCL3	时延测量3	4	\N	0	\N	R	1
100	7	C_SYCL4	时延测量4	4	\N	0	\N	R	1
101	7	C_SYCLTBSZ1	时延同步设置1	1	\N	0	\N	RW	1
102	7	C_SYCLTBSZ2	时延同步设置2	1	\N	0	\N	RW	1
103	7	C_SYCLTBSZ3	时延同步设置3	1	\N	0	\N	RW	1
104	7	C_SYCLTBSZ4	时延同步设置4	1	\N	0	\N	RW	1
105	7	C_GJSN_JDXXSR	近端下行输入过功率	2	\N	1	\N	RW	2
106	7	C_GJSN_JDSXSC	近端上行输出过功率	2	\N	0	\N	RW	2
107	7	C_GJSN_GDK0	光口0断开	2	\N	0	\N	RW	2
108	7	C_GJSN_GDK1	光口1断开	2	\N	0	\N	RW	2
109	7	C_GJSN_GDK2	光口2断开	2	\N	0	\N	RW	2
110	7	C_GJSN_GDK3	光口3断开	2	\N	0	\N	RW	2
111	7	C_GJSN_JDXXALC	近端下行ALC	2	\N	0	\N	RW	2
112	7	C_GJSN_SZMKGJ	数字模块告警	2	\N	0	\N	RW	2
113	8	MNB_JDSXSJ	上行ATT衰减	1	0,30	\N	dB	RW	1
114	8	MNB_JDXXSJ	下行ATT衰减	1	0,30	\N	dB	RW	1
115	8	MNB_JDXXSRGGL	下行输入功率过功率门限	1	-20,10	\N	dBm	RW	1
116	8	MNB_JDXXSRDP	下行输入功率	4	-20,0	\N	\N	R	1
117	8	MNB_JDSXSCDP	上行输出功率	4	-20,0	\N	\N	R	1
118	8	MNB_JDGSGL	光收功率	4	-16,6	\N	\N	R	1
119	8	MNB_JDGFGL	光发功率	4	-24,-2	\N	\N	R	1
120	8	MNB_YDSXSJ	上行ATT衰减	1	0,30	\N	\N	RW	1
121	8	MNB_YDXXSJ	下行ATT衰减	1	0,30	\N	\N	RW	1
122	8	MNB_YDXXSCQGL	下行输出功率欠功率门限	1	20,40	\N	\N	RW	1
123	8	MNB_YDXXSCDP	下行输出功率	4	20,42	\N	\N	R	1
124	8	MNB_YDXXZBB	功放驻波⽐	4	1.1,10	\N	\N	R	1
125	8	MNB_YDGSGL	光收功率	4	-16,6	\N	\N	R	1
126	8	MNB_YDGFGL	光发功率	4	-16,6	\N	\N	R	1
127	8	MNB_YDGFWD	功放温度	4	0,100	\N	\N	R	1
128	8	MNB_YDXXZBBMX	驻波比告警门限	1	1,10	\N	\N	RW	1
129	8	MNB_GJSN_JDSWG	收无光告警使能	2	\N	1	\N	RW	2
130	8	MNB_GJSN_JDFWG	发无光告警使能	2	\N	1	\N	RW	2
131	8	MNB_GJSN_YDXXZBB	下行驻波比告警使能	2	\N	1	\N	RW	2
132	8	MNB_GJSN_YDXXSCQGL	下行输出欠功率告警使能	2	\N	1	\N	RW	2
133	8	MNB_GJSN_YDXXALC	下行ALC告警使能	2	\N	1	\N	RW	2
134	8	MNB_GJSN_YDSXALC	上行ALC告警使能	2	\N	1	\N	RW	2
135	8	MNB_GJSN_YDSWG	收无光告警使能	2	\N	1	\N	RW	2
136	8	MNB_GJSN_YDFWG	发无光告警使能	2	\N	1	\N	RW	2
137	9	MNB_JDSXSJ	上行ATT衰减	1	0,30	\N	dB	RW	1
138	9	MNB_JDXXSJ	下行ATT衰减	1	0,30	\N	dB	RW	1
139	9	MNB_JDXXSRDP	下行输入功率	4	-20,0	\N	\N	R	1
140	9	MNB_JDSXSCDP	上行输出功率	4	-20,0	\N	\N	R	1
141	9	MNB_JDGSGL	光收功率	4	-16,6	\N	\N	R	1
142	9	MNB_JDGFGL	光发功率	4	-24,-2	\N	\N	R	1
143	9	MNB_JDGSJZ	光衰减量	4	\N	\N	\N	R	1
144	9	MNB_YDSXSJ	上行ATT衰减	1	0,30	\N	\N	RW	1
145	9	MNB_YDXXSJ	下行ATT衰减	1	0,30	\N	\N	RW	1
146	9	MNB_YDSXSPKG	上行射频开关	2	\N	0	\N	RW	1
147	9	MNB_YDXXSPKG	下行射频开关	2	\N	0	\N	RW	1
148	9	MNB_YDXXSCDP	下行输出功率	4	20,42	\N	\N	R	1
149	9	MNB_YDXXZBB	功放驻波⽐	4	1.1,10	\N	\N	R	1
150	9	MNB_YDGSGL	光收功率	4	-16,6	\N	\N	R	1
151	9	MNB_YDGFGL	光发功率	4	-16,6	\N	\N	R	1
152	9	MNB_YDGFWD	功放温度	4	0,100	\N	\N	R	1
153	9	MNB_GJSN_JDSXSCGGL	上行输出过功率告警使能	2	\N	1	\N	RW	2
154	9	MNB_GJSN_JDXXSRGGL	下行输入过功率告警使能	2	\N	1	\N	RW	2
155	9	MNB_GJSN_JDSWG	收无光告警使能	2	\N	1	\N	RW	2
156	9	MNB_GJSN_JDFWG	发无光告警使能	2	\N	1	\N	RW	2
157	9	MNB_GJSN_JDFWQSL	服务器失联告警使能	2	\N	1	\N	RW	2
158	9	MNB_GJSN_JDZCMKTXGZ	主从模块通信故障告警使能	2	\N	1	\N	RW	2
159	9	MNB_GJSN_YDGFGW	功放过温告警使能	2	\N	1	\N	RW	2
160	9	MNB_GJSN_YDXXZBB	下行驻波比告警使能	2	\N	1	\N	RW	2
161	9	MNB_GJSN_YDSWG	收无光告警使能	2	\N	1	\N	RW	2
162	9	MNB_GJSN_YDFWG	发无光告警使能	2	\N	1	\N	RW	2
163	9	MNB_GJSN_YDXXSCGGL	下行输出过功率告警使能	2	\N	1	\N	RW	2
\.


--
-- Data for Name: driver_targets; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.driver_targets (id, edge_sa_id, driver_name, desired_driver_id, assigned_by, assigned_at, applied_driver_id, applied_at, status, last_error, applied_spring_port, port_conflict_with) FROM stdin;
2	5	udp_channel_machine	4	\N	2026-04-14 21:10:44.341847	4	2026-04-15 00:16:53.136394	failed	3 consecutive start failures — giving up until manual intervention	\N	\N
3	5	http_moto_channel	5	\N	2026-04-14 22:50:10.291926	5	2026-04-15 00:17:01.657011	failed	3 consecutive start failures — giving up until manual intervention	\N	\N
6	5	udp_simulation_near_num	8	\N	2026-04-14 22:50:10.356178	8	2026-04-15 14:27:21.927504	running	\N	8039	\N
7	5	udp_simulation_near_num_ccu	9	\N	2026-04-14 22:50:10.372444	9	2026-04-15 14:27:22.064164	running	\N	8069	\N
5	5	tcpnear_far_num	7	\N	2026-04-14 22:50:10.338928	7	2026-04-15 14:27:22.200409	running	\N	8019	\N
4	5	tcp_far_num	6	\N	2026-04-14 22:50:10.320994	6	2026-04-15 14:27:22.34687	running	\N	8029	\N
\.


--
-- Data for Name: drivers; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.drivers (id, name, version, description, file_path, file_size, sha256, spring_port, application_name, device_models, uploaded_by, uploaded_at, deleted_at) FROM stdin;
4	udp_channel_machine	1.0.0	real netflex UDP channel machine driver	uploads/drivers/udp_channel_machine-1.0.0.zip	30616374	ddd4e47e981fd690f26afcbed99956cbb37c9f716840d4e431798b2b949e69a0	8049	\N	["Mark1000 MAX"]	\N	2026-04-14 21:09:57.613879	\N
1	channel_machine	1.0.0	声道机驱动	uploads/drivers/channel_machine-1.0.0.zip	1934	a19464996ac55b855c171312a2ab76ea95a255ef40ae20b51affb96e47f471e3	8091	channel_machine	["Mark1000 MAX"]	\N	2026-04-14 18:41:58.586395	2026-04-14 21:45:07.425081
2	channel_machine	1.0.1	\N	uploads/drivers/channel_machine-1.0.1.zip	1934	a19464996ac55b855c171312a2ab76ea95a255ef40ae20b51affb96e47f471e3	8091	channel_machine	["Mark1000 MAX"]	\N	2026-04-14 18:42:54.233432	2026-04-14 21:45:07.441421
3	channel_machine	1.0.2	broken: missing start.sh, expect rollback	uploads/drivers/channel_machine-1.0.2.zip	1582	d294e647006d344c5361901690412fc8c063caee96a9db6887388feff0954eb2	8093	channel_machine	["Mark1000 MAX"]	\N	2026-04-14 19:20:40.910275	2026-04-14 21:45:07.454144
5	http_moto_channel	1.0.0	real netflex driver	uploads/drivers/http_moto_channel-1.0.0.zip	19067826	4225328fa33879beba1f9dc3feee5d5dbb0bb93d51f525c76e57c052662513c3	8059	\N	["SLR5300"]	\N	2026-04-14 22:48:09.699629	\N
6	tcp_far_num	1.0.0	real netflex driver	uploads/drivers/tcp_far_num-1.0.0.zip	20765286	7b67b26b346514b342c0cde2d09ead1a43f3b1363cb7ebc2823fd2ede600a6e0	8029	\N	["DRFT-BDA410/M", "DRFT-BDA410/MITW", "DRFT-BDA88/M", "DRFT-BDA110/M", "DRFT-BDA310/M", "DRFT-BDA810/M"]	\N	2026-04-14 22:48:09.907071	\N
7	tcpnear_far_num	1.0.0	real netflex driver	uploads/drivers/tcpnear_far_num-1.0.0.zip	23197118	67f17cd60c0c66fe74a12b6ec638d907a7437cf9aec41ce8b25b33fc8d5e988d	8019	\N	["DRFS-400/M", "DRFS-88/M", "DRFS-100/M", "DRFS-300/M", "DRFS-800/M"]	\N	2026-04-14 22:48:10.124963	\N
8	udp_simulation_near_num	1.0.0	real netflex driver	uploads/drivers/udp_simulation_near_num-1.0.0.zip	20776582	5051450eb00a18a827f03b89f6cb9e3f795bfe1c9bbcb5673ddee3fe7922b52e	8039	\N	["RFS-100 LT/M,DEV_JDJ", "RFS-400 LT/M,DEV_JDJ", "RFS-800 LT/M,DEV_JDJ", "RFS-88 LT/M,DEV_JDJ", "RFT-BDA110 LT/M,DEV_YDJ", "RFT-BDA310 LT/M,DEV_YDJ", "RFT-BDA410 LT/M,DEV_YDJ", "RFT-BDA400B LT/M,DEV_YDJ", "RFT-BDA810 LT/M,DEV_YDJ", "RFT-BDA88 LT/M,DEV_YDJ"]	\N	2026-04-14 22:48:10.326189	\N
9	udp_simulation_near_num_ccu	1.0.0	real netflex driver	uploads/drivers/udp_simulation_near_num_ccu-1.0.0.zip	20778729	bc7f6b2e83c16e788821e3deba10349dc5508d7d108b1ced668f2ea55fc56839	8069	\N	["RFS-BDA401-2,DEV_JDJ", "RFT-BDA400-U/M,DEV_YDJ", "RFS-BDA400-2/M,DEV_JDJ"]	\N	2026-04-14 22:48:10.539558	\N
\.


--
-- Data for Name: floors; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.floors (id, area_id, name, sort_order, scale, ruler_data, image_path, image_width, image_height, created_at, updated_at, project_id) FROM stdin;
6	1	1F	0	38.57462439965197	{"rulerPoints": [{"x": 1814.2073011142165, "y": 1429.8883189980006}, {"x": 1812.8527041394727, "y": 1632.400566722183}], "pxPerMeter": 38.6, "cropPolygon": [{"x": 2188.0551566856466, "y": 1036.2064565336225}, {"x": 2175.7299958885806, "y": 2071.5199634871524}, {"x": 2332.8757960511703, "y": 2225.5844734504753}, {"x": 3781.0821897064056, "y": 2222.503183251209}, {"x": 3781.0821897064056, "y": 1048.5316173306883}], "_imgW": 5000, "_imgH": 3235}	area_1_floor_6.jpg	\N	\N	2026-03-15 17:13:42.024065	2026-03-15 17:13:42.04274	35
7	1	2F	1	38.57462439965197	{"rulerPoints": [{"x": 1813.036265065007, "y": 1229.4101062244185}, {"x": 1813.3931188922334, "y": 1431.7462262617782}], "pxPerMeter": 38.6, "cropPolygon": [{"x": 2187.869622042137, "y": 1042.1752326819762}, {"x": 2180.7195884124267, "y": 2218.673741020567}, {"x": 2364.5080474885863, "y": 2544.89825588075}, {"x": 3785.7693536091324, "y": 2543.1085516047697}, {"x": 3783.8143139719577, "y": 1039.3414993095018}], "_imgW": 5000, "_imgH": 3235}	area_1_floor_7.jpg	\N	\N	2026-03-15 17:14:54.248323	2026-03-15 17:14:54.257865	35
\.


--
-- Data for Name: notifications; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.notifications (id, user_id, type, title, message, ref_type, ref_id, read_at, created_at) FROM stdin;
1	1	alarm	新告警：风扇告警	设备「smoke dev」触发风扇告警	alarm	1	\N	2026-04-14 08:47:37.542929
2	1	alarm	新告警：过温告警	设备「fake drv」触发过温告警	alarm	2	\N	2026-04-14 08:52:36.577959
3	1	alarm	新告警：过温告警	设备「fake drv」触发过温告警	alarm	3	\N	2026-04-14 09:13:20.652105
4	1	alarm	新告警：过温告警	设备「fake drv」触发过温告警	alarm	4	\N	2026-04-14 11:13:20.754908
5	1	alarm	新告警：过温告警	设备「fake drv」触发过温告警	alarm	5	\N	2026-04-14 11:13:44.506523
6	1	alarm	新告警：过温告警	设备「fake drv」触发过温告警	alarm	6	\N	2026-04-14 11:19:16.636724
8	1	alarm	新告警：过温告警	设备「fake drv」触发过温告警	alarm	8	2026-04-15 08:15:42.535527	2026-04-14 15:30:07.632715
7	1	alarm	新告警：过温告警	设备「fake drv」触发过温告警	alarm	7	2026-04-15 08:15:50.304221	2026-04-14 12:36:06.425332
\.


--
-- Data for Name: operation_logs; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.operation_logs (id, user_id, type, content, ip, created_at) FROM stdin;
1	1	create_user	创建用户 task2_user_1	127.0.0.1	2026-04-13 23:08:12.82682
2	1	create_user	创建用户 task2_user_2	127.0.0.1	2026-04-13 23:08:12.904437
3	1	delete_user	删除用户 #3	127.0.0.1	2026-04-13 23:08:32.293786
4	1	delete_user	删除用户 #4	127.0.0.1	2026-04-13 23:08:32.304383
5	1	create_user	创建用户 eng_test1	127.0.0.1	2026-04-13 23:31:21.025647
6	1	create_user	创建用户 eng_test2	127.0.0.1	2026-04-13 23:31:21.094804
7	1	create_user	创建用户 fire_test	127.0.0.1	2026-04-13 23:31:21.163156
8	1	create_user	创建用户 op_test	127.0.0.1	2026-04-13 23:31:21.230577
9	1	create_service_account	name=smoke_edge_1776127544 role=edge_gateway sa=1	127.0.0.1	2026-04-14 08:45:44.103685
10	1	fingerprint_locked	sa=1 fp=f2a555c477bda4bf...	127.0.0.1	2026-04-14 08:45:44.177832
13	3	create_service_account	name=smoke_edge_1776127656 role=edge_gateway sa=3	127.0.0.1	2026-04-14 08:47:36.945713
14	3	fingerprint_locked	sa=3 fp=f2a555c477bda4bf...	127.0.0.1	2026-04-14 08:47:37.127377
15	3	fingerprint_mismatch	sa=3 expected=f2a555c477bda4bf... got=xxxxxxxxxxxxxxxx...	127.0.0.1	2026-04-14 08:47:37.735363
16	4	create_service_account	name=edge_smoke_persistent role=edge_gateway sa=4	127.0.0.1	2026-04-14 08:50:44.07462
17	4	fingerprint_locked	sa=4 fp=c3987572651d032a...	127.0.0.1	2026-04-14 08:52:36.537893
18	4	fingerprint_locked	sa=4 fp=c3987572651d032a...	127.0.0.1	2026-04-14 12:06:11.922795
19	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 13:55:39.889919
20	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 13:56:03.249192
21	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 13:56:03.503961
22	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 13:56:33.233655
23	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 13:56:33.502678
24	4	reset_fingerprint	sa=4 reason=smoke-re-bind	127.0.0.1	2026-04-14 13:56:37.948536
25	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 13:57:03.235493
26	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 13:57:03.498364
27	5	create_service_account	name=smoke_1776146239 role=edge_gateway sa=5	127.0.0.1	2026-04-14 13:57:19.393206
28	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 13:57:33.232092
29	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 13:57:33.500405
30	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 13:58:03.232697
31	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 13:58:03.501415
32	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 13:58:33.230649
33	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 13:58:33.50154
34	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 13:59:03.229936
35	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 13:59:03.496553
36	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 13:59:33.230762
37	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 13:59:33.498766
38	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:00:03.23359
39	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:00:03.501614
40	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:00:33.233364
41	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:00:33.501991
42	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:01:03.233918
43	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:01:03.502269
44	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:01:33.229186
45	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:01:33.502637
46	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:02:03.232406
47	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:02:03.499405
48	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:02:33.232836
49	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:02:33.501197
50	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:03:03.232938
51	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:03:03.499469
52	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:03:33.229229
53	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:03:33.503341
54	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:04:03.233945
55	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:04:03.501221
56	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:04:33.230522
57	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:04:33.501562
58	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:05:03.229194
59	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:05:03.499588
60	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:05:33.243471
61	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:05:33.509323
62	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:06:03.242766
63	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:06:03.509408
64	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:06:33.235285
65	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:06:33.500922
66	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:07:03.237719
67	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:07:03.500792
68	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:07:33.238153
69	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:07:33.505598
70	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:08:03.23486
71	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:08:03.505212
72	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:08:33.237443
73	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:08:33.498226
74	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:09:03.231351
75	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:09:03.505353
76	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:09:33.237656
77	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:09:33.506589
78	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:10:03.235439
79	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:10:03.510146
80	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:10:33.234977
81	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:10:33.504179
82	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:11:03.237827
83	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:11:03.506647
84	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:11:33.237386
85	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:11:33.502348
86	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:12:03.229959
87	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:12:03.502919
88	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:12:33.235549
89	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:12:33.49783
90	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:13:03.234244
91	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:13:03.505873
92	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:13:33.236057
93	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:13:33.506177
94	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:14:03.237949
95	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:14:03.502792
96	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:14:33.22932
97	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:14:33.506405
98	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:15:03.237086
99	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:15:03.507684
100	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:15:33.238046
101	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:15:33.507741
102	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:16:03.237729
103	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:16:03.497824
104	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:16:33.234046
105	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:16:33.50049
106	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:17:03.235928
107	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:17:03.49795
108	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:17:33.232997
109	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:17:33.504166
110	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:18:03.2383
111	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:18:03.499133
112	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:18:33.237649
113	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:18:33.504132
114	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:19:03.230147
115	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:19:03.506731
116	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:19:33.236424
117	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:19:33.500363
118	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:20:03.235469
119	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:20:03.50787
120	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:20:33.234424
121	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:20:33.497087
122	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:21:03.232618
123	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:21:03.582807
124	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:21:33.230867
125	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:21:33.497739
126	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:22:03.228592
127	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:22:03.497918
128	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:22:33.234524
129	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:22:33.499075
130	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:23:03.233689
131	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:23:03.504971
132	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:23:33.235221
133	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:23:33.497773
134	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:24:03.231312
135	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:24:03.502546
136	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:24:33.2324
137	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:24:33.501157
138	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:25:03.235873
139	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:25:03.500968
140	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:25:33.232182
141	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:25:33.508018
142	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:26:03.235897
143	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:26:03.501325
144	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:26:33.235421
145	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:26:33.50414
146	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:27:03.238321
147	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:27:03.504395
148	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:27:33.232005
149	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:27:33.497504
150	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:28:03.230792
151	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:28:03.5029
152	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:28:33.23285
153	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:28:33.501206
154	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:29:03.234116
155	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:29:03.50147
156	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:29:33.231806
157	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:29:33.50199
158	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:30:03.232699
159	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:30:03.499016
160	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:30:33.231073
161	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:30:33.497196
162	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:31:03.23353
163	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:31:03.50261
164	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:31:33.229204
165	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:31:33.49725
166	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:32:03.232267
167	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:32:03.498371
168	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:32:33.22907
169	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:32:33.500345
170	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:33:03.232245
171	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:33:03.498396
172	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:33:33.236694
173	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:33:33.503851
174	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:34:03.235985
175	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:34:03.505983
176	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:34:33.238132
177	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:34:33.505978
178	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:35:03.230852
179	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:35:03.499879
180	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:35:33.236063
181	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:35:33.50063
182	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:36:03.237347
183	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:36:03.5056
184	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:36:33.238162
185	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:36:33.505838
186	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:37:03.232532
187	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:37:03.507292
188	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:37:33.237014
189	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:37:33.507752
190	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:38:03.237156
191	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:38:03.500447
192	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:38:33.228688
193	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:38:33.505297
194	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:39:03.23627
195	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:39:03.506834
196	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:39:33.236165
197	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:39:33.50349
198	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:40:03.23425
199	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:40:03.501451
200	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:40:33.228789
201	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:40:33.504552
202	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:41:03.230292
203	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:41:03.506161
204	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:41:33.230979
205	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:41:33.5064
206	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:42:03.237615
207	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:42:03.502152
208	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:42:33.23556
209	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:42:33.500683
210	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:43:03.235435
211	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:43:03.506699
212	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:43:33.237697
213	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:43:33.502195
214	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:44:03.233039
215	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:44:03.502071
216	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:44:33.230446
217	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:44:33.502256
218	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:45:03.233423
219	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:45:03.498983
220	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:45:33.232165
221	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:45:33.500978
222	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:46:03.2316
223	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:46:03.502646
224	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:46:33.232916
225	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:46:33.503288
226	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:47:03.228488
227	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:47:03.499043
228	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:47:33.232841
229	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:47:33.49831
230	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:48:03.233946
231	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:48:03.498809
232	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:48:33.230342
233	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:48:33.500393
234	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:49:03.236945
235	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:49:03.502738
236	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:49:33.238015
237	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:49:33.503775
238	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:50:03.236728
239	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:50:03.498717
240	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:50:33.234994
241	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:50:33.506954
242	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:51:03.235902
243	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:51:03.50459
244	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:51:33.230006
245	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:51:33.503648
246	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:52:03.236023
247	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:52:03.503987
248	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:52:33.233194
249	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:52:33.50667
250	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:53:03.232662
251	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:53:03.504303
252	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:53:33.237487
253	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:53:33.506747
254	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:54:03.23045
255	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:54:03.504488
256	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:54:33.235044
257	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:54:33.500859
258	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:55:03.236616
259	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:55:03.506047
260	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:55:33.237104
261	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:55:33.497999
262	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:56:03.233573
263	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:56:03.499615
264	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:56:33.23387
265	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:56:33.498002
266	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:57:03.231074
267	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:57:03.499065
268	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:57:33.23326
269	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:57:33.50137
270	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:58:03.233815
271	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:58:03.503209
272	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:58:33.232485
273	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:58:33.502907
274	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:59:03.232857
275	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:59:03.502856
276	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:59:33.23314
277	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 14:59:33.498943
278	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:00:03.232186
279	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:00:03.498175
280	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:00:33.230021
281	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:00:33.502213
282	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:01:03.227616
283	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:01:03.49901
284	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:01:33.230127
285	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:01:33.505235
286	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:02:03.230757
287	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:02:03.502191
288	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:02:33.226624
289	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:02:33.502072
290	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:03:03.23188
291	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:03:03.498283
292	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:03:33.230844
293	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:03:33.499188
294	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:04:03.228757
295	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:04:03.50049
296	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:04:33.301554
297	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:04:33.507821
298	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:05:03.229996
299	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:05:03.501049
300	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:05:33.233059
301	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:05:33.501338
302	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:06:03.232975
303	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:06:03.502308
304	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:06:33.230134
305	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:06:33.497011
306	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:07:03.233157
307	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:07:03.503158
308	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:07:33.234423
309	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:07:33.500181
310	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:08:03.232779
311	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:08:03.505928
312	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:08:33.229916
313	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:08:33.501907
314	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:09:03.237121
315	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:09:03.50261
316	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:09:33.23266
317	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:09:33.499391
318	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:10:03.229811
319	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:10:03.49804
320	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:10:33.234481
321	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:10:33.499424
322	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:11:03.235893
323	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:11:03.505764
324	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:11:33.237709
325	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:11:33.505927
326	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:12:03.229946
327	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:12:03.50513
328	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:12:33.235878
329	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:12:33.502794
330	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:13:03.232873
331	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:13:03.498089
332	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:13:33.23218
333	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:13:33.499678
334	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:14:03.229194
335	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:14:03.501563
336	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:14:33.230065
337	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:14:33.50032
338	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:15:03.232448
339	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:15:03.498021
340	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:15:33.233294
341	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:15:33.500419
342	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:16:03.231777
343	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:16:03.499895
344	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:16:33.230205
345	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:16:33.502981
346	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:17:03.232258
347	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:17:03.500164
348	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:17:33.232828
349	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:17:33.501605
350	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:18:03.22994
351	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:18:03.504148
352	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:18:33.231146
353	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:18:33.502398
354	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:19:03.231333
355	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:19:03.49868
356	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:19:33.230411
357	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:19:33.498884
358	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:20:03.233553
359	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:20:03.496711
360	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:20:33.231753
361	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:20:33.501028
362	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:21:03.23233
363	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:21:03.499349
364	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:21:33.232458
365	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:21:33.502067
366	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:22:03.232839
367	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:22:03.502215
368	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:22:33.229302
369	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:22:33.502104
370	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:23:03.231253
371	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:23:03.50189
372	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:23:33.233591
373	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:23:33.498225
374	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:24:03.231641
375	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:24:03.499787
376	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:24:33.230629
377	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:24:33.501458
378	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:25:03.231643
379	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:25:03.500807
380	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:25:33.239843
381	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:25:33.507298
382	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:26:03.240252
383	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:26:03.507107
384	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:26:33.234827
385	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:26:33.504259
386	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:27:03.233257
387	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:27:03.500621
388	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:27:33.233114
389	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:27:33.501476
390	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:28:03.232522
391	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:28:03.498991
392	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:28:33.230917
393	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:28:33.500986
394	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:29:03.231561
395	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:29:03.502021
396	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:29:33.231759
397	\N	service_token_fail	api_key mismatch prefix=sk_edge_	127.0.0.1	2026-04-14 15:29:33.501184
398	5	fingerprint_locked	sa=5 fp=c3987572651d032a...	127.0.0.1	2026-04-14 15:30:07.56075
399	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:50:42.177583
400	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:50:42.30103
401	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:50:42.431908
402	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:50:42.560281
403	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:50:52.182549
404	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:50:52.306278
405	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:50:52.426332
406	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:50:52.549579
407	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:51:02.169983
408	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:51:02.302062
409	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:51:02.432298
410	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:51:02.572931
411	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:51:12.170967
412	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:51:12.292582
413	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:51:12.423619
414	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:51:12.549979
415	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:51:22.166326
416	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:51:22.294206
417	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:51:22.430036
418	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:51:22.554183
419	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:51:32.172029
420	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:51:32.293724
421	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:51:32.426025
422	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:51:32.548685
423	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:51:42.167341
424	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:51:42.293988
425	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:51:42.431466
426	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:51:42.556302
427	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:51:52.186373
428	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:51:52.316313
429	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:51:52.440811
430	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:51:52.564792
431	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:52:02.17543
432	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:52:02.302677
433	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:52:02.42768
434	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:52:02.550177
435	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:52:12.170338
436	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:52:12.300762
437	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:52:12.430504
438	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:52:12.552046
439	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:52:22.185108
441	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:52:22.426371
443	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:52:32.229556
445	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:52:32.490045
448	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:52:42.296925
450	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:52:42.544361
451	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:52:52.20778
453	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:52:52.450056
440	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:52:22.308665
442	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:52:22.552355
444	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:52:32.416811
446	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:52:32.710684
447	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:52:42.176243
449	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:52:42.424848
452	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:52:52.356787
454	5	fingerprint_mismatch	sa=5 expected=c3987572651d032a... got=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:52:52.634352
455	5	reset_fingerprint	sa=5 reason=smoke test rebind after edge db reset	127.0.0.1	2026-04-14 18:52:54.238887
456	5	fingerprint_locked	sa=5 fp=smoke-edge-fp-12...	127.0.0.1	2026-04-14 18:53:02.171918
\.


--
-- Data for Name: patrol_checkins; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.patrol_checkins (id, task_id, checkpoint_id, personnel_id, device_id, checkin_at, position_lng, position_lat, source, event_type, is_success, exception_id) FROM stdin;
1	1	\N	\N	\N	2024-05-28 22:55:03	\N	\N	\N	start	t	\N
2	1	90	\N	\N	2024-05-28 22:56:29	\N	\N	\N	checkpoint	t	\N
3	1	89	\N	\N	2024-05-28 22:57:09	\N	\N	\N	checkpoint	t	\N
4	2	\N	\N	\N	2024-05-28 23:05:02	\N	\N	\N	start	t	\N
5	2	88	\N	\N	2024-05-28 23:09:34	\N	\N	\N	checkpoint	t	\N
6	3	\N	\N	\N	2024-05-28 23:14:02	\N	\N	\N	start	t	\N
7	3	91	\N	\N	2024-05-28 23:14:53	\N	\N	\N	checkpoint	t	\N
8	3	90	\N	\N	2024-05-28 23:15:32	\N	\N	\N	checkpoint	t	\N
9	3	89	\N	\N	2024-05-28 23:16:12	\N	\N	\N	checkpoint	t	\N
10	3	88	\N	\N	2024-05-28 23:16:52	\N	\N	\N	checkpoint	t	\N
11	3	\N	\N	\N	2024-05-28 23:16:52	\N	\N	\N	finish	t	\N
12	4	\N	\N	\N	2024-05-30 19:03:04	\N	\N	\N	start	t	\N
13	4	90	\N	\N	2024-05-30 19:04:59	\N	\N	\N	checkpoint	t	\N
14	4	89	\N	\N	2024-05-30 19:05:38	\N	\N	\N	checkpoint	t	\N
15	4	88	\N	\N	2024-05-30 19:06:19	\N	\N	\N	checkpoint	t	\N
16	4	91	\N	\N	2024-05-30 19:07:38	\N	\N	\N	checkpoint	t	\N
17	4	\N	\N	\N	2024-05-30 19:07:39	\N	\N	\N	finish	t	\N
18	5	\N	\N	\N	2024-05-31 11:00:03	\N	\N	\N	start	t	\N
55	18	\N	\N	\N	2024-05-31 22:01:52	\N	\N	\N	start	t	\N
56	18	92	\N	\N	2024-05-31 22:01:52	\N	\N	\N	checkpoint	t	\N
57	18	\N	\N	\N	2024-05-31 22:01:53	\N	\N	\N	finish	t	\N
58	19	\N	\N	\N	2024-05-31 22:19:07	\N	\N	\N	start	t	\N
59	19	92	\N	\N	2024-05-31 22:19:07	\N	\N	\N	checkpoint	t	\N
60	19	\N	\N	\N	2024-05-31 22:19:08	\N	\N	\N	finish	t	\N
61	20	\N	\N	\N	2024-06-01 11:00:01	\N	\N	\N	start	t	\N
62	21	\N	\N	\N	2024-06-02 11:00:01	\N	\N	\N	start	t	\N
63	22	\N	\N	\N	2024-06-03 11:00:01	\N	\N	\N	start	t	\N
65	25	\N	\N	\N	2024-11-12 15:52:03	\N	\N	\N	start	t	\N
66	26	\N	\N	\N	2024-11-12 16:01:03	\N	\N	\N	start	t	\N
67	27	\N	\N	\N	2024-11-12 16:02:03	\N	\N	\N	start	t	\N
68	24	\N	\N	\N	2024-11-13 00:00:03	\N	\N	\N	start	t	\N
69	28	\N	\N	\N	2024-11-13 15:49:02	\N	\N	\N	start	t	\N
70	29	\N	\N	\N	2024-11-13 16:01:02	\N	\N	\N	start	t	\N
71	30	\N	\N	\N	2024-11-14 15:49:02	\N	\N	\N	start	t	\N
72	31	\N	\N	\N	2024-11-14 16:01:02	\N	\N	\N	start	t	\N
73	32	\N	\N	\N	2024-11-15 16:01:02	\N	\N	\N	start	t	\N
74	33	\N	\N	\N	2024-11-16 16:01:03	\N	\N	\N	start	t	\N
75	34	\N	\N	\N	2024-11-17 16:01:02	\N	\N	\N	start	t	\N
76	35	\N	\N	\N	2024-11-18 16:01:02	\N	\N	\N	start	t	\N
77	36	\N	\N	\N	2024-11-19 16:01:02	\N	\N	\N	start	t	\N
78	37	\N	\N	\N	2024-11-20 16:01:03	\N	\N	\N	start	t	\N
79	38	\N	\N	\N	2024-11-21 16:01:03	\N	\N	\N	start	t	\N
80	39	\N	\N	\N	2024-11-22 16:01:02	\N	\N	\N	start	t	\N
81	40	\N	\N	\N	2024-11-23 16:01:02	\N	\N	\N	start	t	\N
82	41	\N	\N	\N	2024-11-24 16:01:03	\N	\N	\N	start	t	\N
83	42	\N	\N	\N	2024-11-25 16:01:03	\N	\N	\N	start	t	\N
\.


--
-- Data for Name: patrol_checkpoints; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.patrol_checkpoints (id, name, type, position_lng, position_lat, area_id, floor_id, indoor_pos_x, indoor_pos_y, created_at, deleted_at, project_id) FROM stdin;
4	点1	outdoor	\N	\N	\N	\N	\N	\N	2023-08-07 19:00:48	\N	35
23	路由器	outdoor	\N	\N	\N	\N	\N	\N	2023-08-08 22:05:16	\N	35
24	路由器2	outdoor	\N	\N	\N	\N	\N	\N	2023-08-08 22:05:16	\N	35
25	路由器	outdoor	\N	\N	\N	\N	\N	\N	2023-08-10 13:56:07	\N	35
26	路由器2	outdoor	\N	\N	\N	\N	\N	\N	2023-08-10 13:56:07	\N	35
27	路由器	outdoor	\N	\N	\N	\N	\N	\N	2023-08-10 13:56:24	\N	35
28	路由器2	outdoor	\N	\N	\N	\N	\N	\N	2023-08-10 13:56:25	\N	35
32	路由器	outdoor	\N	\N	\N	\N	\N	\N	2023-08-11 17:26:32	\N	35
33	路由器2	outdoor	\N	\N	\N	\N	\N	\N	2023-08-11 17:26:32	\N	35
34	光猫1	outdoor	\N	\N	\N	\N	\N	\N	2023-08-11 17:26:32	\N	35
35	2	outdoor	\N	\N	\N	\N	\N	\N	2023-08-11 17:27:24	\N	35
36	路由器	outdoor	\N	\N	\N	\N	\N	\N	2023-08-11 17:27:24	\N	35
37	路由器2	outdoor	\N	\N	\N	\N	\N	\N	2023-08-11 17:27:24	\N	35
38	光猫1	outdoor	\N	\N	\N	\N	\N	\N	2023-08-11 17:27:24	\N	35
39	路由器	outdoor	\N	\N	\N	\N	\N	\N	2023-08-14 13:57:22	\N	35
40	路由器2	outdoor	\N	\N	\N	\N	\N	\N	2023-08-14 13:57:23	\N	35
41	光猫1	outdoor	\N	\N	\N	\N	\N	\N	2023-08-15 15:16:28	\N	35
43	2	outdoor	\N	\N	\N	\N	\N	\N	2023-08-29 22:39:08	\N	35
44	路由器2	outdoor	\N	\N	\N	\N	\N	\N	2023-08-29 22:39:08	\N	35
45	光猫1	outdoor	\N	\N	\N	\N	\N	\N	2023-08-29 22:39:08	\N	35
46	测试机	outdoor	\N	\N	\N	\N	\N	\N	2023-08-29 22:39:08	\N	35
52	测试机	outdoor	\N	\N	\N	\N	\N	\N	2023-08-30 17:18:57	\N	35
60	路由器	outdoor	\N	\N	\N	\N	\N	\N	2023-09-08 10:57:09	\N	35
61	2	outdoor	\N	\N	\N	\N	\N	\N	2023-09-08 10:57:09	\N	35
88	销售区域-MA12天线	outdoor	\N	\N	\N	\N	\N	\N	2024-05-21 14:37:58	\N	35
89	移动信标点01	outdoor	\N	\N	\N	\N	\N	\N	2024-05-21 14:37:58	\N	35
90	小会议室-MA12天线	outdoor	\N	\N	\N	\N	\N	\N	2024-05-21 14:37:59	\N	35
91	展示厅02-MA12天线	outdoor	\N	\N	\N	\N	\N	\N	2024-05-21 14:37:59	\N	35
92	移动信标点02	outdoor	\N	\N	\N	\N	\N	\N	2024-05-31 17:46:17	\N	35
93	移动信标点02	outdoor	\N	\N	\N	\N	\N	\N	2024-11-12 15:52:56	\N	35
94	移动信标点01	outdoor	\N	\N	\N	\N	\N	\N	2024-11-12 15:52:57	\N	35
95	展示厅01-MA12天线	outdoor	\N	\N	\N	\N	\N	\N	2024-11-12 15:52:57	\N	35
96	展示厅02-MA12天线	outdoor	\N	\N	\N	\N	\N	\N	2024-11-12 15:52:57	\N	35
97	销售区域-MA12天线	outdoor	\N	\N	\N	\N	\N	\N	2024-11-12 15:52:57	\N	35
98	门口入口-MA12天线	outdoor	\N	\N	\N	\N	\N	\N	2024-11-12 15:52:57	\N	35
99	小会议室-MA12天线	outdoor	\N	\N	\N	\N	\N	\N	2024-11-12 15:52:57	\N	35
100	移动信标点02	outdoor	\N	\N	\N	\N	\N	\N	2024-11-12 15:59:36	\N	35
101	移动信标点01	outdoor	\N	\N	\N	\N	\N	\N	2024-11-12 15:59:36	\N	35
102	展示厅02-MA12天线	outdoor	\N	\N	\N	\N	\N	\N	2024-11-12 15:59:36	\N	35
103	门口入口-MA12天线	outdoor	\N	\N	\N	\N	\N	\N	2024-11-12 15:59:36	\N	35
104	小会议室-MA12天线	outdoor	\N	\N	\N	\N	\N	\N	2024-11-12 15:59:36	\N	35
105	销售区域-MA12天线	outdoor	\N	\N	\N	\N	\N	\N	2024-11-12 15:59:37	\N	35
\.


--
-- Data for Name: patrol_exceptions; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.patrol_exceptions (id, task_id, reporter_id, exception_type, location_desc, photos, remark, status, area_id, floor_id, position_lng, position_lat, resolved_by, resolved_at, resolution_note, created_at, updated_at, deleted_at) FROM stdin;
\.


--
-- Data for Name: patrol_plans; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.patrol_plans (id, name, route_id, start_date, end_date, time_start, time_end, schedule, week_days, status, created_at, deleted_at, serial_number, member_ids, project_id) FROM stdin;
1	五月底六月初每天早上11点巡更	33	2024-05-31	2024-06-04	11:00	11:30	daily	\N	completed	2024-05-31 10:28:40	\N	JH000001	[82]	35
2	schedule	34	2024-11-06	2024-11-14	15:48	16:48	weekly	\N	completed	2024-11-12 15:51:45	\N	JH000002	[65]	35
3	Schedule-demo002	36	2024-11-12	2024-12-31	16:00	17:00	daily	\N	running	2024-11-12 16:00:22	\N	JH000003	[98, 65]	35
\.


--
-- Data for Name: patrol_route_points; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.patrol_route_points (id, route_id, checkpoint_id, seq_order, waypoints) FROM stdin;
1	7	4	0	\N
2	15	23	0	\N
3	15	24	0	\N
4	16	25	0	\N
5	16	26	0	\N
6	17	27	0	\N
7	17	28	0	\N
8	19	32	0	\N
9	19	33	0	\N
10	19	34	0	\N
11	20	35	0	\N
12	20	36	0	\N
13	20	37	0	\N
14	20	38	0	\N
15	21	39	0	\N
16	21	40	0	\N
17	21	41	0	\N
18	23	43	0	\N
19	23	44	0	\N
20	23	45	0	\N
21	23	46	0	\N
22	24	52	0	\N
23	24	60	0	\N
24	24	61	0	\N
25	33	88	0	\N
26	33	89	0	\N
27	33	90	0	\N
28	33	91	0	\N
29	34	92	0	\N
30	35	93	0	\N
31	35	94	0	\N
32	35	95	0	\N
33	35	96	0	\N
34	35	97	0	\N
35	35	98	0	\N
36	35	99	0	\N
37	36	100	0	\N
38	36	101	0	\N
39	36	102	0	\N
40	36	103	0	\N
41	36	104	0	\N
42	36	105	0	\N
\.


--
-- Data for Name: patrol_routes; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.patrol_routes (id, name, mode, created_at, deleted_at, project_id) FROM stdin;
7	111	seq	2023-08-07 19:00:48	\N	25
15	新路线	seq	2023-08-08 22:05:16	\N	25
16	路线1	seq	2023-08-10 13:56:07	\N	25
17	路线2	seq	2023-08-10 13:56:24	\N	25
19	路线004	seq	2023-08-11 17:26:32	\N	25
20	路线005	seq	2023-08-11 17:27:23	\N	25
21	815巡更路线	seq	2023-08-15 15:16:28	\N	25
23	测试路线829	seq	2023-08-29 22:39:08	\N	25
24	测试路线0830	seq	2023-08-30 13:35:22	\N	25
33	5月测试路径	seq	2024-05-07 15:25:24	\N	35
34	测试 移动信标点2	seq	2024-05-31 17:46:17	\N	35
35	Route-demo001	seq	2024-11-12 15:52:56	\N	35
36	Route-demo002	seq	2024-11-12 15:59:36	\N	19
\.


--
-- Data for Name: patrol_tasks; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.patrol_tasks (id, plan_id, name, route_id, task_date, time_start, time_end, status, created_at, serial_number, member_ids, completion_pct, execution_time, started_at, finished_at, is_notified, project_id) FROM stdin;
1	\N	5月28日22点测试巡更	33	2024-05-28	22:55	23:05	cancelled	2024-05-28 22:51:42	RW000001	[82]	50.00	\N	\N	\N	t	35
2	\N	28日凌晨测试巡更	33	2024-05-28	23:05	23:20	cancelled	2024-05-28 23:03:18	RW000002	[82]	25.00	\N	\N	\N	t	35
3	\N	2月28日巡更测试	33	2024-05-28	23:14	23:24	completed	2024-05-28 23:12:53	RW000003	[82, 91]	100.00	170	2024-05-28 23:14:00	2024-05-28 23:24:00	t	35
4	\N	0530晚测试	33	2024-05-30	19:03	19:10	completed	2024-05-30 19:02:55	RW000004	[82]	100.00	275	2024-05-30 19:03:00	2024-05-30 19:10:00	t	35
5	1	2024-05-31五月底六月初每天早上11点巡更	33	2024-05-31	11:00	11:30	overdue	2024-05-31 10:29:01	RW000005	[82]	0.00	\N	\N	\N	t	35
20	1	2024-06-01五月底六月初每天早上11点巡更	33	2024-06-01	11:00	11:30	overdue	2024-06-01 00:00:03	RW000020	[82]	0.00	\N	\N	\N	t	35
21	1	2024-06-02五月底六月初每天早上11点巡更	33	2024-06-02	11:00	11:30	overdue	2024-06-02 00:00:02	RW000021	[82]	0.00	\N	\N	\N	t	35
19	\N	陆的测试02	34	2024-05-31	22:19	22:20	completed	2024-05-31 22:17:48	RW000019	[91]	100.00	1	2024-05-31 22:19:00	2024-05-31 22:20:00	t	35
24	\N	test001	34	2024-11-13	00:00	00:00	overdue	2024-11-12 15:46:53	RW000024	[65]	\N	\N	\N	\N	t	35
27	\N	Task_Demo001	36	2024-11-12	00:00	00:00	overdue	2024-11-12 16:01:37	RW000027	[98]	\N	\N	2024-11-12 00:00:00	\N	t	19
25	2	2024-11-12schedule	34	2024-11-12	15:48	16:48	overdue	2024-11-12 15:52:02	RW000025	[65]	0.00	\N	\N	\N	t	35
26	3	2024-11-12Schedule-demo002	36	2024-11-12	16:00	17:00	overdue	2024-11-12 16:01:02	RW000026	[98, 65]	0.00	\N	\N	\N	t	35
31	3	2024-11-14Schedule-demo002	36	2024-11-14	16:00	17:00	overdue	2024-11-14 00:00:02	RW000031	[98, 65]	0.00	\N	\N	\N	t	35
32	3	2024-11-15Schedule-demo002	36	2024-11-15	16:00	17:00	overdue	2024-11-15 00:00:02	RW000032	[98, 65]	0.00	\N	\N	\N	t	35
33	3	2024-11-16Schedule-demo002	36	2024-11-16	16:00	17:00	overdue	2024-11-16 00:00:02	RW000033	[98, 65]	0.00	\N	\N	\N	t	35
34	3	2024-11-17Schedule-demo002	36	2024-11-17	16:00	17:00	overdue	2024-11-17 00:00:02	RW000034	[98, 65]	0.00	\N	\N	\N	t	35
35	3	2024-11-18Schedule-demo002	36	2024-11-18	16:00	17:00	overdue	2024-11-18 00:00:02	RW000035	[98, 65]	0.00	\N	\N	\N	t	35
36	3	2024-11-19Schedule-demo002	36	2024-11-19	16:00	17:00	overdue	2024-11-19 00:00:01	RW000036	[98, 65]	0.00	\N	\N	\N	t	35
37	3	2024-11-20Schedule-demo002	36	2024-11-20	16:00	17:00	overdue	2024-11-20 00:00:02	RW000037	[98, 65]	0.00	\N	\N	\N	t	35
22	1	2024-06-03五月底六月初每天早上11点巡更	33	2024-06-03	11:00	11:30	overdue	2024-06-03 00:00:02	RW000022	[82]	0.00	\N	\N	\N	t	35
41	3	2024-11-24Schedule-demo002	36	2024-11-24	16:00	17:00	overdue	2024-11-24 00:00:01	RW000041	[98, 65]	0.00	\N	\N	\N	t	35
28	2	2024-11-13schedule	34	2024-11-13	15:48	16:48	overdue	2024-11-13 00:00:02	RW000028	[65]	0.00	\N	\N	\N	t	35
29	3	2024-11-13Schedule-demo002	36	2024-11-13	16:00	17:00	overdue	2024-11-13 00:00:02	RW000029	[98, 65]	0.00	\N	\N	\N	t	35
30	2	2024-11-14schedule	34	2024-11-14	15:48	16:48	overdue	2024-11-14 00:00:01	RW000030	[65]	0.00	\N	\N	\N	t	35
38	3	2024-11-21Schedule-demo002	36	2024-11-21	16:00	17:00	overdue	2024-11-21 00:00:02	RW000038	[98, 65]	0.00	\N	\N	\N	t	35
39	3	2024-11-22Schedule-demo002	36	2024-11-22	16:00	17:00	overdue	2024-11-22 00:00:02	RW000039	[98, 65]	0.00	\N	\N	\N	t	35
40	3	2024-11-23Schedule-demo002	36	2024-11-23	16:00	17:00	overdue	2024-11-23 00:00:02	RW000040	[98, 65]	0.00	\N	\N	\N	t	35
42	3	2024-11-25Schedule-demo002	36	2024-11-25	16:00	17:00	overdue	2024-11-25 00:00:02	RW000042	[98, 65]	0.00	\N	\N	\N	t	35
43	3	2024-11-26Schedule-demo002	36	2024-11-26	16:00	17:00	overdue	2024-11-26 00:00:01	RW000043	[98, 65]	0.00	\N	\N	\N	t	35
18	\N	陆的测试01	34	2024-05-31	22:01	22:02	completed	2024-05-31 22:00:56	RW000018	[91]	100.00	1	2024-05-31 22:01:40	2024-05-31 22:02:40	t	35
\.


--
-- Data for Name: personnel; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.personnel (id, name, department, location_desc, position_lng, position_lat, area_id, floor_id, indoor_pos_x, indoor_pos_y, phone, gender, age, employee_id, bound_device_id, is_online, created_at, updated_at, deleted_at, nickname, avatar, email, birthday, role, status, remark, last_active_at, project_id) FROM stdin;
19	和源	保安一部	\N	\N	\N	\N	\N	\N	\N	19542814205		\N		\N	\N	2023-06-27 10:52:15	2023-07-04 11:51:35	\N				\N	engineer	active		\N	19
1	wjl		\N	\N	\N	\N	\N	\N	\N	15330520868	女	\N		\N	\N	2023-03-08 16:30:58	2023-04-14 18:11:33	\N	122	https://www.netflexcloud.com/upload/image/202303/1678330720UpFK.jpg		\N	engineer	active		\N	1
2	人员2		\N	\N	\N	\N	\N	\N	\N		男	\N		\N	\N	2023-03-09 09:50:55	\N	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	engineer	disabled		\N	1
3	人员3		\N	\N	\N	\N	\N	\N	\N		男	\N		\N	\N	2023-03-09 09:56:42	2024-06-17 16:52:10	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	engineer	disabled		\N	1
4	孟祥瑞		\N	\N	\N	\N	\N	\N	\N	13270817671		\N		\N	\N	2023-03-09 10:32:57	2023-08-09 15:53:00	\N				\N	engineer	active		\N	1
5	闵		\N	\N	\N	\N	\N	\N	\N	13651066836	男	12		\N	\N	2023-03-10 09:47:02	2024-01-11 09:42:01	\N				\N	security	active		\N	1
6	倪捷		\N	\N	\N	\N	\N	\N	\N	13003258568		\N		\N	\N	2023-03-10 10:52:33	2023-05-25 20:14:25	\N	jamesni			\N	engineer	active		\N	1
7	董禕		\N	\N	\N	\N	\N	\N	\N	13816962733		\N		\N	\N	2023-03-15 12:15:23	2023-06-02 06:57:57	\N				\N	engineer	active		\N	1
8	时雪峰		\N	\N	\N	\N	\N	\N	\N	13564922312		\N		\N	\N	2023-04-03 09:52:44	2023-04-03 13:09:55	\N	时雪峰			\N	engineer	active		\N	1
9	郭磊		\N	\N	\N	\N	\N	\N	\N	15900976494		\N		\N	\N	2023-04-03 09:54:34	2023-04-03 10:02:59	\N				\N	engineer	active		\N	1
10	人员10		\N	\N	\N	\N	\N	\N	\N		男	\N		\N	\N	2023-04-06 18:08:01	\N	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	engineer	disabled		\N	1
11	测试		\N	\N	\N	\N	\N	\N	\N	17772413463		\N		\N	\N	2023-04-07 15:41:48	2023-04-10 09:57:00	\N				\N	engineer	active		\N	1
12	人员12		\N	\N	\N	\N	\N	\N	\N		男	\N		\N	\N	2023-04-14 18:14:08	\N	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	engineer	disabled		\N	1
13	人员13		\N	\N	\N	\N	\N	\N	\N	15623568573		\N		\N	\N	2023-05-18 10:40:50	2023-05-18 10:41:10	\N				\N	engineer	active		\N	1
14	人员14		\N	\N	\N	\N	\N	\N	\N	13771697681	男	\N		\N	\N	2023-05-18 19:15:44	2023-06-21 16:24:58	\N		https://www.netflexcloud.com/upload/image/202306/1687268772K9aF.jpg		\N	engineer	active		\N	1
15	人员15		\N	\N	\N	\N	\N	\N	\N		男	\N		\N	\N	2023-05-31 15:21:19	\N	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	engineer	disabled		\N	1
16	人员16		\N	\N	\N	\N	\N	\N	\N		男	\N		\N	\N	2023-05-31 15:25:35	2023-05-31 15:25:55	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	engineer	disabled		\N	1
17	大哇塞		\N	\N	\N	\N	\N	\N	\N	13070616808		\N		\N	\N	2023-05-31 15:27:08	2023-05-31 15:27:43	\N	大哇塞			\N	engineer	active		\N	1
18	人员18		\N	\N	\N	\N	\N	\N	\N		男	\N		\N	\N	2023-06-08 15:46:22	\N	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	engineer	disabled		\N	1
25	测试1		\N	\N	\N	\N	\N	\N	\N	15236547896	男	\N		\N	\N	2023-08-01 13:59:58	2023-08-01 13:59:58	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	security	active		\N	1
26	测试2		\N	\N	\N	\N	\N	\N	\N	15254785412	女	\N		\N	\N	2023-08-01 14:06:28	2023-08-01 14:06:28	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	security	active		\N	1
27	测试3		\N	\N	\N	\N	\N	\N	\N	15236541258	男	\N		\N	\N	2023-08-01 15:35:26	2023-08-01 15:35:26	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	security	active		\N	1
28	测试4		\N	\N	\N	\N	\N	\N	\N	13123654789	男	30		\N	\N	2023-08-01 15:48:03	2023-08-01 15:48:03	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	security	active		\N	1
29	测试5		\N	\N	\N	\N	\N	\N	\N	15232145632	男	30		\N	\N	2023-08-01 16:07:18	2023-08-02 11:29:02	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	security	active		\N	1
66	蔡旭	保安一部	\N	\N	\N	\N	\N	\N	\N	17671665131	男	19		\N	\N	2023-08-18 16:07:18	2023-10-11 14:26:12	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	security	active		\N	19
63	bob	保安一部	\N	\N	\N	\N	\N	\N	\N	17488455321	男	18		\N	\N	2023-08-11 16:39:21	2023-10-17 12:06:55	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	security	active		\N	19
60	黎明	保安一部	\N	\N	\N	\N	\N	\N	\N	15230214596	男	38		\N	\N	2023-08-11 16:11:07	2023-08-11 16:11:07	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	engineer	active		\N	19
52	王五	保安一部	\N	\N	\N	\N	\N	\N	\N	17617317421	男	19		\N	\N	2023-08-06 22:21:25	2023-08-06 22:21:25	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	engineer	active		\N	19
62	11		\N	\N	\N	\N	\N	\N	\N	11		1		\N	\N	2023-08-11 16:35:03	2023-08-11 16:35:03	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	security	active		\N	1
65	tom		\N	\N	\N	\N	\N	\N	\N	17521243506	男	22		\N	\N	2023-08-16 06:41:22	2024-11-12 15:58:02	\N	Tom 胡鸣	http://heyuantest.aixinyuanmeng.cn/upload/image/202308/1692168102GbSa.jpg		\N	security	active		\N	1
67	陆		\N	\N	\N	\N	\N	\N	\N	138176409223	男	30		\N	\N	2023-08-28 07:04:47	2023-10-19 13:30:43	\N	123			\N	security	active		\N	1
68	陈		\N	\N	\N	\N	\N	\N	\N	1234567911	男	18		\N	\N	2023-10-09 14:46:43	2023-10-19 11:27:46	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	security	active		\N	1
69	陆2		\N	\N	\N	\N	\N	\N	\N	138176409224	男	11		\N	\N	2023-10-09 12:59:55	2023-10-23 09:43:36	\N	陆2			\N	security	active		\N	1
70	157		\N	\N	\N	\N	\N	\N	\N	17671645131		19		\N	\N	2023-10-10 03:18:56	2024-01-06 17:04:07	\N				\N	security	active		\N	1
71	刘		\N	\N	\N	\N	\N	\N	\N	12312312311	男	18		\N	\N	2023-10-19 13:58:07	2023-10-19 13:58:11	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	security	active		\N	1
72	陈述		\N	\N	\N	\N	\N	\N	\N	15666156165	男	12		\N	\N	2023-10-19 14:06:52	2023-10-19 14:07:48	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	security	active		\N	1
73	刘超		\N	\N	\N	\N	\N	\N	\N	12312222222	男	111		\N	\N	2023-10-19 14:07:13	2023-10-19 14:07:48	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	security	active		\N	1
74	陆3		\N	\N	\N	\N	\N	\N	\N	1381764092233	男	39		\N	\N	2023-10-23 01:44:28	2024-11-12 15:58:02	\N	陆3			\N	security	active		\N	1
76	大刘巡更		\N	\N	\N	\N	\N	\N	\N	1555557788555	男	33		\N	\N	2023-11-08 09:45:06	2023-12-07 10:07:21	\N	大刘			\N	security	active		\N	1
79	豆浆豆浆		\N	\N	\N	\N	\N	\N	\N	1381764082279		\N		\N	\N	2023-11-24 08:47:37	2023-11-28 16:35:16	\N	是啥			\N	security	active		\N	1
81	大刘运维		\N	\N	\N	\N	\N	\N	\N	19710215221	男	\N		\N	\N	2023-11-30 02:59:03	2024-05-07 17:03:41	\N	大刘运维			\N	engineer	active		\N	1
84	人员84		\N	\N	\N	\N	\N	\N	\N	15768110616	男	\N		\N	\N	2023-12-12 16:28:54	2023-12-12 16:29:06	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	engineer	active		\N	1
93	人员93		\N	\N	\N	\N	\N	\N	\N		男	\N		\N	\N	2024-04-02 09:47:42	\N	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	engineer	disabled		\N	1
47	张三	保安一部	\N	\N	\N	\N	\N	\N	\N	15968742357	男	28		\N	\N	2023-08-03 10:58:05	2023-08-03 10:58:05	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	security	active		\N	19
46	测试22	保安一部	\N	\N	\N	\N	\N	\N	\N	19547854126	女	26		\N	\N	2023-08-02 17:09:00	2023-08-03 13:46:19	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	security	active		\N	19
41	测试17	保安一部	\N	\N	\N	\N	\N	\N	\N	15936547852	男	23		\N	\N	2023-08-02 16:50:12	2023-08-03 16:47:59	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	security	active		\N	19
38	测试14	保安一部	\N	\N	\N	\N	\N	\N	\N	18457854125	男	21		\N	\N	2023-08-02 16:49:02	2023-08-03 14:28:54	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	security	active		\N	19
36	测试12	保安一部	\N	\N	\N	\N	\N	\N	\N	13145625478	男	20		\N	\N	2023-08-02 16:46:13	2023-08-03 16:48:15	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	security	active		\N	19
34	测试10	保安一部	\N	\N	\N	\N	\N	\N	\N	13122125478	女	24		\N	\N	2023-08-02 14:46:29	2023-08-03 16:48:23	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	security	active		\N	19
30	李四	保安一部	\N	\N	\N	\N	\N	\N	\N	15232145879	男	30		\N	\N	2023-08-02 10:41:52	2023-08-10 13:47:22	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	security	active		\N	19
24	11	保安一部	\N	\N	\N	\N	\N	\N	\N	33	男	11		\N	\N	2023-07-31 15:46:12	2023-10-09 22:03:24	\N	22	http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png	11@11.com	\N	engineer	active		\N	19
64	测试1	保安二部	\N	\N	\N	\N	\N	\N	\N	15236541236	女	18		\N	\N	2023-08-16 06:09:30	2023-10-17 12:03:20	\N		http://heyuantest.aixinyuanmeng.cn/upload/image/202308/1692166180H93F.jpeg		\N	security	active		\N	19
61	雄安	保安二部	\N	\N	\N	\N	\N	\N	\N	17671645115	男	18		\N	\N	2023-08-11 16:32:17	2023-08-11 16:32:17	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	security	active		\N	19
58	邓艾	保安二部	\N	\N	\N	\N	\N	\N	\N	17671645111	男	12		\N	\N	2023-08-11 15:56:12	2023-08-11 15:56:12	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	engineer	active		\N	19
57	刘六	保安二部	\N	\N	\N	\N	\N	\N	\N	17671645312	男	18		\N	\N	2023-08-11 15:53:15	2023-08-11 15:53:15	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	engineer	active		\N	19
51	张三	保安二部	\N	\N	\N	\N	\N	\N	\N	17617617611	男	18		\N	\N	2023-08-06 22:19:39	2023-08-06 22:19:39	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	engineer	active		\N	19
49	1111	保安二部	\N	\N	\N	\N	\N	\N	\N	13817640123	男	\N		\N	\N	2023-08-03 06:52:50	2023-08-17 09:40:10	\N	1111			\N	engineer	active		\N	19
20	哈哈	保安二部	\N	\N	\N	\N	\N	\N	\N	153305208682		\N		\N	\N	2023-07-11 05:51:26	2023-08-03 13:48:30	\N	哈哈			\N	engineer	active		\N	19
59	皑皑	保安三部	\N	\N	\N	\N	\N	\N	\N	15616516261	男	12		\N	\N	2023-08-11 15:57:48	2023-08-11 15:57:48	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	engineer	active		\N	19
56	测试	保安三部	\N	\N	\N	\N	\N	\N	\N	15290672887	女	18		\N	\N	2023-08-10 12:16:06	2023-08-16 14:06:57	\N		http://heyuantest.aixinyuanmeng.cn/upload/image/202308/1691669776Eiyt.jpeg		\N	security	active		\N	19
55	赵四	保安三部	\N	\N	\N	\N	\N	\N	\N	17671645311	女	12		\N	\N	2023-08-09 22:58:35	2023-08-10 11:14:32	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	engineer	active		\N	19
40	测试16	测试一部	\N	\N	\N	\N	\N	\N	\N	15965478954	男	25		\N	\N	2023-08-02 16:49:53	2023-08-03 16:48:03	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	security	active		\N	1
37	测试13	测试一部	\N	\N	\N	\N	\N	\N	\N	18452145698	男	23		\N	\N	2023-08-02 16:48:34	2023-08-03 16:48:11	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	security	active		\N	1
44	测试20	测试二部	\N	\N	\N	\N	\N	\N	\N	15930202654	女	26		\N	\N	2023-08-02 16:51:22	2023-08-03 15:07:24	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	security	active		\N	1
43	测试19	测试二部	\N	\N	\N	\N	\N	\N	\N	15236520123	男	23		\N	\N	2023-08-02 16:50:56	2023-08-03 16:47:51	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	security	active		\N	1
39	测试15	测试二部	\N	\N	\N	\N	\N	\N	\N	18456324587	男	26		\N	\N	2023-08-02 16:49:27	2023-08-03 16:48:07	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	security	active		\N	1
35	测试11	测试二部	\N	\N	\N	\N	\N	\N	\N	13125478965	男	20		\N	\N	2023-08-02 16:44:10	2023-08-03 16:48:19	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	security	active		\N	1
32	测试8	测试二部	\N	\N	\N	\N	\N	\N	\N	18478541236	男	21		\N	\N	2023-08-02 10:45:08	2023-08-03 16:48:33	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	security	active		\N	1
31	测试7	测试二部	\N	\N	\N	\N	\N	\N	\N	15202102136	男	25		\N	\N	2023-08-02 10:44:14	2023-08-03 16:48:41	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	security	active		\N	1
45	丽丽	测试三部	\N	\N	\N	\N	\N	\N	\N	13451343625	女	24		\N	\N	2023-08-02 16:52:04	2023-08-04 14:17:16	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	security	active		\N	1
42	测试18	测试三部	\N	\N	\N	\N	\N	\N	\N	15987453698	男	23		\N	\N	2023-08-02 16:50:34	2023-08-03 16:47:55	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	security	active		\N	1
33	测试9	测试三部	\N	\N	\N	\N	\N	\N	\N	15232014587	女	28		\N	\N	2023-08-02 10:45:42	2023-08-04 16:49:17	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	security	active		\N	1
91	电热	保安部门	\N	\N	\N	\N	\N	\N	\N	13817640922	男	\N		\N	\N	2023-12-14 20:56:06	2024-11-12 15:58:02	\N				\N	security	active		\N	35
82	大刘的巡更测试账号	保安部门	\N	\N	\N	\N	\N	\N	\N	15555577885	男	\N	666	\N	\N	2023-12-07 01:46:25	2024-11-12 15:58:02	\N	大刘巡更			\N	security	active		\N	35
80	陆44	保安	\N	\N	\N	\N	\N	\N	\N	13817640922444	男	22		\N	\N	2023-11-28 08:35:18	2024-05-29 22:01:09	\N	哈哈哈			\N	security	active		\N	35
75	小王	保安	\N	\N	\N	\N	\N	\N	\N	19616216111	男	18		\N	\N	2023-10-23 14:13:55	2024-05-29 22:01:23	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	security	active		\N	35
96	NeroChen	保安6队	\N	\N	\N	\N	\N	\N	\N	18721173866	男	32	008	\N	\N	2024-09-12 11:59:54	2024-09-12 12:01:03	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	security	active		\N	35
77	张	保安6队	\N	\N	\N	\N	\N	\N	\N	18674649111		\N		\N	\N	2023-11-17 07:44:55	2024-05-29 22:01:15	\N				\N	security	active		\N	35
95	何工	666	\N	\N	\N	\N	\N	\N	\N	17602334124	男	20	136	\N	\N	2024-05-07 15:46:20	2024-07-19 13:24:16	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	security	active		\N	35
94	王小二	666	\N	\N	\N	\N	\N	\N	\N	15555577884	男	30		\N	\N	2024-05-07 15:20:28	2024-11-12 15:58:02	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	security	active		\N	35
98	Personnel_Magagement	7777	\N	\N	\N	\N	\N	\N	\N	17521028583	男	18	110	\N	\N	2024-11-12 15:58:01	2024-11-12 15:58:02	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	security	active		\N	35
97	张三	7777	\N	\N	\N	\N	\N	\N	\N	13585959795	男	18	112112112	\N	\N	2024-11-08 17:34:06	2024-11-08 17:34:06	\N		http://heyuantest.aixinyuanmeng.cn/uploads/20221013/s794XHtbtH7jsuA4lgJX6PiojQ1mCyyU15nFonk1.png		\N	security	active		\N	35
\.


--
-- Data for Name: product_types; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.product_types (id, product_type, name, model, brand, mn, spec, description, created_at, updated_at) FROM stdin;
1	信道机	DMR数字智能信道机 400MHz 25W	Mark1000 MAX	和源通信	HYPSMXI40	频率范围：400-470MHz -功率 25W -网讯平台 -数模兼容	\N	\N	2023-03-10 02:07:11
2	对讲机	DMR常规对讲机	PNR2000	和源通信	HYTD4MA	频率范围：400~470MHz，锂电池 2000mAh	\N	\N	2023-03-10 02:09:10
4	近端机	常规光纤近端机 150MHz	RFS-100 LT	和源通信	HYR2SN010	频率范围：150~170MHz 带宽：≤20M 远端携带：4 功能： 正面状态灯	\N	\N	2023-03-10 02:10:17
5	远端机	常规光纤远端直放站 150MHz 10W	RFT-BDA110 LT	和源通信	HYR3SN310	频率范围：157-161/163-167MHz 带宽：≤4M 输出：10W  功能： 正面状态灯	\N	\N	2023-03-10 02:10:51
6	近端机	常规光纤近端机 350-450MHz	RFS-400 LT	和源通信	HYR2SN030	频率范围：350~450MHz 带宽：≤100M 远端携带：4  功能： 正面状态灯	\N	\N	2023-03-10 02:14:17
7	远端机	常规光纤远端直放站400MHz 2W	RFT-BDA400B LT	和源通信	HYR3SN140	频率范围：410-414/420-424MHz 带宽：≤4M 输出：2W  功能：正面状态灯	\N	\N	2023-03-10 02:14:48
8	远端机	常规光纤远端直放站413MHz 2W	RFT-BDA400B LT	和源通信	HYR3SN14A	频率范围：403-405/413-415MHz 带宽：≤4M 输出：2W  功能：正面状态灯	\N	\N	2023-03-10 02:15:08
9	远端机	常规光纤远端直放站400MHz 10W	RFT-BDA410 LT	和源通信	HYR3SN340	频率范围：410-414/420-424MHz 带宽：≤4M 输出：10W  功能： 正面状态灯	\N	\N	2023-03-10 02:15:47
10	近端机	智能光纤近端机 350-450MHz	RFS-400 LT/M	和源通信	HYR2SI030	频率范围：350~450MHz 带宽：≤15M 远端携带：4   功能： 网讯平台	\N	\N	2023-03-10 02:16:02
11	远端机	智能光纤远端直放站 400MHz 2W	RFT-BDA400B LT/M	和源通信	HYR3SI140	频率范围：410-414/420-424MHz 带宽：≤4M 输出：2W 1U机箱 功能： 网讯平台	\N	\N	2023-03-10 02:16:13
12	远端机	智能光纤远端直放站 400MHz 10W	RFT-BDA410 LT/M	和源通信	HYR3SI340	频率范围：410-414/420-424MHz 带宽：≤4M 输出：10W  功能： 正面状态灯/网讯平台	\N	\N	2023-03-10 02:16:45
13	近端机	智能光纤近端机 150MHz	RFS-100 LT/M	和源通信	HYR2SI010	频率范围：150~170MHz 带宽：≤20M 远端携带：4 功能： 正面状态灯/网讯平台	\N	\N	2023-03-10 02:16:54
14	远端机	智能光纤远端直放站 150MHz 10W	RFT-BDA110 LT/M	和源通信	HYR3SI310	频率范围：157-161/163-167MHz 带宽：≤4M 输出：10W  功能： 正面状态灯/网讯平台	\N	\N	2023-03-10 02:17:05
15	合路器	定向耦合合路器 150MHz	E-FH150-2	和源通信	HYMFC2A10	频率范围：163-167MHz 单端口承载功率：50W;插入损耗：≤4.0dB接入端口数量：2;安装方式：机柜式;	\N	\N	2023-03-10 02:21:04
16	合路器	定向耦合合路器 150MHz	E-FH150-4	和源通信	HYMFC4A10	频率范围：163-167MHz 单端口承载功率：50W;插入损耗：≤7.0dB接入端口数量：4;安装方式：机柜式;	\N	\N	2023-03-10 02:21:13
17	分路器	分路器 150MHz	E-JF150-2	和源通信	HYMJC2010	频率范围：130-170MHz 单端口承载功率：1W 插入损耗：≤3.5dB 接入端口数量：2 安装方式：机柜式 尺寸 1U	\N	\N	2023-03-10 02:21:29
18	分路器	分路器 150MHz	E-JF150-4	和源通信	HYMJC4010	频率范围：163-167MHz 单端口承载功率：50W;插入损耗：≤7.0dB接入端口数量：4;安装方式：机柜式;	\N	\N	2023-03-10 02:21:37
19	合路器	定向耦合合路器 350MHz	E-FH350-4	和源通信	ECM1B042CZ2	频率范围：350-390MHz 单端口承载功率：50W;插入损耗：≤8.5dB接入端口数量：4;安装方式：机柜式;尺寸：2U	\N	\N	2023-03-10 02:22:09
20	合路器	定向耦合合路器 400MHz	E-FH400-2	和源通信	ECM1B022CZ1	频率范围：400-430MHz 单端口承载功率：50W 插入损耗：≤5.5dB 接入端口数量：2 安装方式：机柜 尺寸2U	\N	\N	2023-03-10 02:22:27
21	合路器	定向耦合合路器 400MHz	E-FH400-4	和源通信	ECM1B042CZ1	频率范围：400-430MHz 单端口承载功率：50W 插入损耗：≤8.5dB 接入端口数量：4 安装方式：机柜式 尺寸2U	\N	\N	2023-03-10 02:22:46
22	合路器	定向耦合合路器 400MHz	E-FH400-6	和源通信	ECM1B062CZ1	频率范围：400-430MHz 单端口承载功率：50W;插入损耗：≤11dB;接入端口数量：6;安装方式：机柜式;尺寸：2U	\N	\N	2023-03-10 02:23:02
23	合路器	定向耦合合路器 400MHz	E-FH400-8	和源通信	ECM1B082CZ1	频率范围：400-430MHz 单端口承载功率：50W;插入损耗：≤12dB;接入端口数量：8;安装方式：机柜式;尺寸：2U	\N	\N	\N
24	分路器	分路器 350-430MHz	E-JF350/400-2	和源通信	EDE1BU2xCZ1	频率范围：350-430MHz 单端口承载功率：1W 插入损耗：≤3.8dB 接入端口数量：2 安装方式：机柜式 尺寸1U	\N	\N	\N
25	分路器	分路器 350-430MHz	E-JF350/400-4	和源通信	EDE1BU4xCZ1	频率范围：350-430MHz 单端口承载功率：1W 插入损耗：≤7.5dB 接入端口数量：4 安装方式：机柜式 尺寸1U	\N	\N	\N
26	分路器	分路器 350-430MHz	E-JF350/400-6	和源通信	EDE1BU6xCZ1	频率范围：350-430MHz 单端口承载功率：1W 插入损耗：≤9.5dB 接入端口数量：6 安装方式：机柜式 尺寸1U	\N	\N	\N
27	分路器	分路器 350-430MHz	E-JF350/400-8	和源通信	EDE1BU8xCZ1	频率范围：350-430MHz 单端口承载功率：1W 插入损耗：≤10.5dB 接入端口数量：8 安装方式：机柜式 尺寸1U	\N	\N	\N
28	双工器	双工器 150MHz	E-SGQ150D	和源通信	HYMDF2A10	频率范围：:157.3-160.6/163.0-166.3MHz;单端口承载功率：50W 插入损耗：≤2.0dB 收发频率间隔：5.7M 隔离方式：带通 工作带宽：2M（可调） 安装方式：机柜式;	\N	\N	2023-03-10 02:27:33
29	双工器	窄带双工器 400MHz	E-SGQ400N	和源通信	EDULN4N1CZ1	频率范围：410-414/420-424MHz 隔离方式：带阻 工作带宽：1.5M 单端口承载功率：50W 插入损耗：≤2.0dB 收发频率间隔：10M 安装方式：机柜式	\N	\N	2023-03-10 02:27:42
30	双工器	窄带双工器 400MHz	E-SGQ400N	和源通信	EDULN4N1CZ2	频率范围：402-406/412-416MHz 隔离方式：带阻 工作带宽：1.5M 单端口承载功率：50W 插入损耗：≤2.0dB 收发频率间隔：10M 安装方式：机柜式	\N	\N	\N
31	双工器	双工器 400MHz	E-SGQ400D	和源通信	EDULB4H1CZ1	频率范围：410-414/420-424MHz 单端口承载功率：50W 插入损耗：≤2.0dB 收发频率间隔：10M 隔离方式：带通 工作带宽：4M 安装方式：机柜式 尺寸：2U	\N	\N	\N
32	双工器	双工器 400MHz	E-SGQ400D	和源通信	EDULB4H1CZ2	频率范围：402-406/412-416MHz 单端口承载功率：50W 插入损耗：≤2.0dB 收发频率间隔：10M 隔离方式：带通 工作带宽：4M 安装方式：机柜式 尺寸：2U	\N	\N	\N
33	双工器	双工器 350MHz	E-SGQ350D	和源通信	EDUPB5H1CZ1	频率范围：351-356/361-366MHz 单端口承载功率：50W 插入损耗：≤2.0dB 收发频率间隔：10M 隔离方式：带通 工作带宽：5M 安装方式：机柜式 尺寸：2U	\N	\N	\N
34	双工器	双工器 380MHz	E-SGQ380D	和源通信	EDUPB4H1CZ1	频率范围：372-376/382-386MHz 单端口承载功率：50W 插入损耗：≤2.0dB 收发频率间隔：10M 隔离方式：带通 工作带宽：4M 安装方式：机柜式 尺寸：2U	\N	\N	\N
49	天线	超薄室内全向吸顶天线 300-430MHz	MA10	和源通信	HYAIOCN4Y	频率范围:351-430MHz    承载功率：100W    性能：室内全向    天线增益：0dBi    防护等级：IP65	\N	\N	2023-03-10 02:39:02
50	天线	室内全向吸顶天线 150-430MHz	E-ANTO LT	和源通信	HYAIOCN1N	频率范围：88-430MHz 承载功率：50W 性能：室内全向 天线增益：0dBi	\N	\N	\N
51	天线	室外全向玻璃钢天线 400-430MHz	E-ANTG 400	和源通信	EANLOMO5HR1	频率范围：400-430MHz 增益：5dBi 防护等级：IP65 辐射方向：全向 最大承载功率：50W 接头类型：N-Femade	\N	\N	\N
52	天线	室外全向玻璃钢天线 350-380MHz	E-ANTG 350	和源通信	EANPOMO5HR1	频率范围：350-380MHz 增益：5dBi 防护等级：IP65 辐射方向：全向 最大承载功率：50W 接头类型：N-Femade 特性：室外	\N	\N	\N
53	天线	室外全向玻璃钢天线	E-ANTG-150	和源通信	EANFOMO5HR1	频率范围:150-170MHz,增益:5dBi,防护等级:IP65,辐射方向:全向,最大承载功率:50W,接头类型:N-Femade,特性:室外	\N	\N	\N
54	天线	室外定向板状天线 400-430MHz	E-ANTD 400	和源通信	EAN2OFD2TE2	频率范围：400-430MHz 增益：2.5dBi 防护等级：IP65 辐射方向：定向 最大承载功率：50W 接头类型：N-Femade 特性：室外	\N	\N	\N
55	天线	室外八木定向天线 88MHz	E-ANTY 100	和源通信	OANFOYD7MJ1	频率范围：087-108MHz 增益：6dBi 防护等级：IP65 辐射方向：定向 最大承载功率：50W 接头类型：N-Femade 特性：室外	\N	\N	\N
57	信道机	DMR数字智能信道机 350MHz 25W	Mark1000 MAX	和源通信	HYPSMXI30	频率范围：350~400MHz-功率 25W-网讯平台-数模兼容	\N	\N	2023-03-10 02:07:40
59	近端机	常规光纤近端机 88MHz	RFS-88 LT	和源通信	HYR2SN000	频率范围：87-108MHz   远端携带：4 功能：正面状态灯/面板调试；	\N	\N	\N
60	远端机	常规光纤远端直放站 88MHz 10W	RFT-BDA88 LT	和源通信	HYR3SN300	频率范围：87-108MHz；带宽:≤21M；输出：10W；2U机柜；功能：正面状态灯/面板调试；	\N	\N	\N
61	近端机	常规光纤近端机 800MHz	RFS-800 LT	和源通信	HYR2SN080	频率范围：800-870MHz   远端携带：4 功能：正面状态灯/面板调试；	\N	\N	\N
62	远端机	常规光纤远端直放站 800MHz 10W	RFT-BDA810 LT	和源通信	HYR3SN380	频率范围：806-821/851-866MHz   带宽：≤15M   输出：10W   2U机柜   功能：正面状态灯	\N	\N	\N
63	远端机	智能光纤远端直放站 350MHz 10W	RFT-BDA310 LT/M	和源通信	HYR3SI330	频率范围：351-356/361-366MHz 带宽：≤5M 输出：10W 2U机箱 功能： 正面状态灯/网讯平台	\N	\N	\N
64	近端机	智能光纤近端机  800MHz	RFS-800 LT/M	和源通信	HYR2SI080	频率范围：800-890MHz 带宽：≤15M 远端携带：4  功能： 网讯平台	\N	\N	\N
65	远端机	智能光纤远端直放站 800MHz 10W	RFT-BDA810 LT/M	和源通信	HYR3SI380	频率范围：806~821/851-866MHz 带宽：≤15M 输出：10W 2U机箱 功能： 正面状态灯/网讯平台	\N	\N	\N
66	近端机	智能光纤近端机 88MHz	RFS-88 LT/M	和源通信	HYR2SI000	频率范围：87-108MHz 远端携带：4 功能：正面状态灯/面板调试	\N	\N	\N
67	远端机	智能光纤远端直放站 88MHz 10W	RFT-BDA88 LT/M	和源通信	HYR3SI300	频率范围：87-108MHz；带宽:≤21M；输出：10W；2U机柜；功能：正面状态灯/面板调试	\N	\N	\N
68	近端机	数字智能光纤近端机 88MHz	DRFS-88/M	和源通信	HYR2DI000	频率范围：87-108MHz  远端携带：32 数字型 功能：触摸屏/网讯平台	\N	\N	2023-03-10 02:35:45
69	远端机	数字智能光纤远端直放站 88MHz 10W	DRFT-BDA88/M	和源通信	HYR3DI300	频率范围：87-108MHz；带宽:≤21M；输出：10W；数字型 功能：触摸屏/网讯平台 扩展：馈电	\N	\N	2023-03-10 02:36:08
70	近端机	数字智能光纤近端机 150MHz	DRFS-100/M	和源通信	HYR2DI010	频率范围：150~170MHz 带宽：≤20M  远端携带：32  数字型 功能：触摸屏/网讯平台	\N	\N	\N
71	远端机	数字智能光纤远端直放站 150MHz 10W	DRFT-BDA110/M	和源通信	HYR3DI310	频率范围：157-161/163-167MHz 带宽：≤4M；输出：10W；数字型 功能：触摸屏/网讯平台 扩展：馈电	\N	\N	\N
72	近端机	数字智能光纤近端机 350MHz	DRFS-300/M	和源通信	HYR2DI030	频率范围：350MHz  远端携带：32  数字型 功能：触摸屏/网讯平台	\N	\N	\N
73	远端机	数字智能光纤远端直放站 350MHz 10W	DRFT-BDA310/M	和源通信	HYR3DI330	频率范围：351-356/361-366MHz；带宽:≤21M；输出：10W；数字型 功能：触摸屏/网讯平台 扩展：馈电	\N	\N	\N
74	近端机	数字智能光纤近端机 400MHz	DRFS-400/M	和源通信	HYR2DI040	频率范围：410-414/420-424MHz    远端携带：32   数字型   功能：触摸屏/网讯平台	\N	\N	\N
75	远端机	数字智能光纤远端直放站 400MHz 10W	DRFT-BDA410/M	和源通信	HYR3DI340	频率范围：410-414/420-424MHz    数字带宽：≤4M    输出：10W  数字型     功能：触摸屏/网讯平台   扩展：馈电	\N	\N	\N
76	远端机	数字智能光纤交织型远端直放站 400MHz 10W	DRFT-BDA410/MITW	和源通信	HYR3DI34J	频率范围：410-414/420-424MHz    带宽：≤4M    输出：10W    数字交织型     功能：触摸屏/网讯平台    扩展：馈电	\N	\N	\N
77	近端机	数字智能光纤近端机 800MHz	DRFS-800/M	和源通信	HYR2DI080	频率范围：800-890MHz   远端携带：32  数字型 功能：触摸屏/网讯平台	\N	\N	\N
78	远端机	数字智能光纤远端直放站 800MHz 10W	DRFT-BDA810/M	和源通信	HYR3DI380	频率范围：806~821/851-866MHz 带宽：≤15M ；输出：10W；数字型 功能：触摸屏/网讯平台 扩展：馈电	\N	\N	\N
80	双工器	双工器 800MHz	E-SGQ800D	和源通信	EDUPGFH1CZ1	频率范围：806-821/851-866MHz 单端口承载功率：50W 插入损耗：≤2.0dB 收发频率间隔：45M 隔离方式：带通 工作带宽：15M 安装方式：机柜式 尺寸：2U	\N	\N	\N
81	合路器	系统合路器 300-300MHz	E-FHP2000-2	和源通信	HYMPC2A30	频率范围：351-366/372-386MHz 单端口承载功率：50W 插入损耗：≤2.0dB 接入端口数量：2	\N	\N	\N
82	合路器	系统合路器 300-400MHz	E-FHP2000-2	和源通信	ECM1BB22CZ1	频率范围：351-366/402-416MHz 单端口承载功率：50W 插入损耗：≤1.5dB 接入端口数量：2 安装方式：机柜式 尺寸：2U	\N	\N	\N
83	合路器	系统合路器 300-400MHz	E-FHP2000-2	和源通信	ECM1BB22CZ2	频率范围：351-366/410-424MHz 单端口承载功率：50W 插入损耗：≤1.5dB 接入端口数量：2 安装方式：机柜式 尺寸：2U	\N	\N	\N
84	合路器	系统合路器 300-300-400MHz	E-FHP2000-3	和源通信	ECM4BB32CZ1	频率范围：351-366/372-386/410-424MHz 单端口承载功率：50W 插入损耗：≤2.0dB 接入端口数量：3 安装方式：机柜式 尺寸：2U	\N	\N	\N
85	合路器	系统合路器 88-300-400MHz	E-FHP2000-3	和源通信	ECM5BB32CZ1	频率范围：87-108/351-366/410-424MHz 单端口承载功率：50W 插入损耗：≤2.0dB 接入端口数量：3 安装方式：机柜式 尺寸：2U	\N	\N	\N
86	合路器	系统合路器 88-300-400MHz	E-FHP2000-3	和源通信	ECM5BB32CZ2	频率范围：87-108/351-366/402-416MHz 单端口承载功率：50W 插入损耗：≤2.0dB 接入端口数量：3 安装方式：机柜式 尺寸：2U	\N	\N	\N
87	合路器	系统合路器 400-400MHz	E-FHP2000-2	和源通信	EHYR321092	频率范围：400-430MHz 单端口承载功率:50W 插入损耗:≤4dB 工作带宽:30M 接入端口数量:2 安装方式:机柜式 尺寸:2U	\N	\N	\N
88	合路器	系统合路器 400-800MHz	E-FHP2000-2	和源通信	EHYR321078	频率范围：400-424/806-866MHz 单端口承载功率：50W 接入端口数量：2 安装方式：机柜式	\N	\N	\N
89	合路器	系统合路器 300-400-800MHz	E-FHP2000-3	和源通信	EHYR321079	频率范围：351-365/400-424/806-866MHz 单端口承载功率：50W 接入端口数量：3 安装方式：机柜式	\N	\N	\N
90	合路器	系统合路器 88-150-350MHz	E-FHP2000-3	和源通信	HYMPC3AA0	频率范围：87-108MHz/163-166MHz/361-366MHz 单端口承载功率：50W;插入损耗：≤12dB;接入端口数量：3   安装方式：机柜式;尺寸：2U	\N	\N	\N
109	信道机	DMR数字智能信道机 400MHz 25W	Mark1000 MAX	和源通信	HYPSMX130	频率范围：400-470MHz -功率 25W -网讯平台 -数模兼容	\N	2022-08-30 02:11:04	2023-03-10 02:07:58
110	远端机	智能光纤远端直放站 350MHz 10W	RFT-BDA310 LT/M	和源通信	RFT-BDA310LT/M	暂无	\N	2022-09-02 02:19:39	2022-09-02 02:20:25
111	近端机	数字近端机	DRFS-400/M	和源通信	EHYR521069	暂无	暂无	2022-10-25 10:21:48	2022-10-25 10:21:48
112	天线	智能室内全向吸顶天线	MA11	和源通信	HYAIOCL4Y	频率范围:88-430MHZ 承载功率:100W 性能:室内全向天线增益:0 dBi 信号电平检测	暂无	2022-11-07 08:57:58	2023-03-10 02:38:05
113	天线	智能室内蓝牙全向吸顶天线	MA12	和源通信	HYAIOCL4Y	频率范围:88-430MHZ 承载功率:100W 性能:室内全向天线增益:0 dBi 信号电平检测	暂无	2022-11-07 09:00:15	2023-03-10 02:38:30
114	合路器	合路器	ECM1B022KT1	和源通信	2021031BU2xCZ102200	频率范围：350-390MHz 单端口承载功率：50W;插入损耗：≤8.5dB接入端口数量：4;安装方式：机柜式;尺寸：2U	\N	2022-11-07 09:15:14	2022-11-07 09:15:44
115	信道机	DMR数字常规信道机	SLR5300	摩托罗拉	AZR10QBGANQ1AN	频率范围:136-174MHz;最大功率:25W 机柜式 尺寸:1U 供电220VAC 内置功能：IP互联；可扩展:智能信道共享&多站智能信道共享&Cmax;监控能力:系统网管 I代监控&网讯云平台-	\N	2023-03-07 09:16:23	2023-03-10 02:50:03
116	信道机	123	HYGCT6P	111	HYGCT6P	频率范围:136-174MHz;最大功率:25W 机柜式 尺寸:1U 供电220VAC 内置功能：IP互联；可扩展:智能信道共享&多站智能信道共享&Cmax;监控能力:系统网管 I代监控&网讯云平台-	\N	2023-03-07 09:16:23	2023-03-10 02:50:03
117	未知	常规锂离子电池	PNR2000	和源通信	HYTCANR01	DC3.7V，3800mAh，14.06Wh	和源通信，常规锂离子电池	2024-05-23 12:41:09	2024-05-23 12:41:09
118	未知	智能锂离子电池	PNR2000	和源通信	HYTCANR02	DC3.7V，3800mAh,14.06Wh	和源通信智能电池，可上报电池电量、状态等数据，为日常工作增产提效	2024-05-23 12:45:44	2024-05-23 12:45:44
119	近端机	OMU-2	RFS-400 LT/M	EVERTAC SOLUTION	SGR2SI030	UHF, 350~470MHz, BW 15MHz, 4FP, NetFLEX	\N	2024-07-08 15:36:36	2024-07-08 15:36:36
120	远端机	ORU-2	RFT-BDA400B LT/M	EVERTAC SOLUTION	SGR3SI14S	UHF, 400-470MHz, BW 4M, 33dBm/2W, WMD, REMOTE, NetFLEX	\N	2024-07-08 15:38:44	2024-07-08 15:49:32
\.


--
-- Data for Name: project_contact_users; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.project_contact_users (project_id, user_id) FROM stdin;
\.


--
-- Data for Name: project_engineering_users; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.project_engineering_users (project_id, user_id) FROM stdin;
1	5
\.


--
-- Data for Name: project_maintenance_users; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.project_maintenance_users (project_id, user_id) FROM stdin;
\.


--
-- Data for Name: projects; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.projects (id, name, type, code, province, city, county, address, location, channel_machine_num, terminal_num, intercom_num, engineering_unit_id, operating_unit_id, sort_order, tag, status, beacon_threshold_min, beacon_threshold_max, effective_time, created_at, updated_at, deleted_at) FROM stdin;
1	上海虹桥国家会展中心	5	SH0001	310000	310100	310118	崧泽大道333号	[[121.297709, 31.19357], [121.295509, 31.192515], [121.29488, 31.192496], [121.300257, 31.184864], [121.309383, 31.186136], [121.309077, 31.187149], [121.303911, 31.194691], [121.301486, 31.19537], [121.301283, 31.195335]]	3	72	500	31	19	50		1	\N	\N	\N	2022-03-17 05:16:15	2022-10-26 08:47:21	\N
2	上海翔殷路隧道	7	SH0002	310000	310100	310115	五洲大道28号	[[121.555373, 31.304998], [121.55541, 31.30499], [121.555313, 31.30455], [121.558494, 31.303394], [121.561902, 31.30258], [121.56486, 31.302245], [121.567396, 31.302349], [121.567249, 31.302776], [121.565784, 31.3027], [121.564518, 31.302751], [121.562884, 31.302902], [121.561509, 31.303115], [121.559786, 31.303492], [121.558, 31.304055], [121.555366, 31.305103], [121.555385, 31.30491], [121.55539, 31.304926]]	1	2	15	31	20	50		1	1	100	\N	2022-04-06 02:51:23	2023-12-07 21:25:47	\N
3	上海浦东文华东方酒店	4	SH0003	310000	310100	310115	浦东南路111号	[[121.506754, 31.243815], [121.506818, 31.243772], [121.507158, 31.243239], [121.507593, 31.243029], [121.508627, 31.243232], [121.508434, 31.244095], [121.508254, 31.244066]]	4	8	15	32	21	50		1	\N	\N	\N	2022-04-06 03:42:04	2022-10-10 06:33:30	\N
5	上海浦东博物馆	5	SH0005	310000	310100	310115	世纪大道1952号	[[121.538012, 31.221207], [121.53798, 31.221176], [121.537785, 31.22105], [121.536696, 31.219419], [121.536355, 31.218186], [121.538417, 31.217467], [121.538915, 31.218132], [121.539846, 31.218307], [121.540116, 31.218815], [121.540493, 31.219945], [121.540404, 31.219946]]	2	7	60	33	24	50		1	\N	\N	\N	2022-04-06 03:47:45	2022-10-10 06:34:33	\N
6	上海中芯南方国际	10	SH0006	310000	310100	310115	哈雷路59号	[[121.605324, 31.217101], [121.605134, 31.21719], [121.606777, 31.212902], [121.610301, 31.213783], [121.608896, 31.217883], [121.60787, 31.217863]]	3	12	80	33	23	50		1	\N	\N	\N	2022-04-06 03:52:11	2022-10-10 06:34:46	\N
17	国际客运中心	14	SH0017	310000	310100	310109	上海市虹口区东大名路500号.东大名路558号	[[121.501203, 31.247676], [121.499103, 31.246702], [121.497911, 31.246192], [121.496577, 31.245744], [121.496167, 31.246554], [121.497085, 31.247617], [121.498704, 31.248198], [121.500904, 31.248139]]	4	5	30	3	41	50		1	\N	\N	\N	2022-10-31 03:16:57	2023-04-07 05:54:38	\N
19	海外演示项目	2	SH0019	310000	310100	310107	武威路88弄19号楼6楼	[[103.75267, 1.32879], [103.75252, 1.32846], [103.75292, 1.32831], [103.75302, 1.32865]]	2	2	3	43	42	50		1	\N	\N	\N	2023-01-11 05:49:01	2023-03-10 02:03:49	\N
25	百联中环购物广场	3	SH0025	310000	310100	310107	真光路1288号	[[121.383668, 31.247824], [121.383727, 31.247779], [121.382167, 31.24489], [121.384231, 31.243765], [121.385795, 31.247305], [121.385795, 31.247305]]	10	70	4343	3	22	50		1	100	200	\N	2023-06-26 08:24:52	2023-08-18 11:01:02	\N
35	办公室平台	1	SH0035	310000	310100	310107	上海市普陀区武威路88弄19号楼6楼	[[121.376128, 31.279835], [121.375996, 31.278947], [121.375715, 31.278949], [121.37557, 31.278287], [121.377384, 31.277988], [121.377743, 31.278235], [121.377995, 31.279603]]	12	12	12	38	37	50		1	1	70	\N	2023-09-11 13:43:01	2024-08-30 10:28:08	\N
58	冒烟并发-3	1	P20260413017					\N	0	0	0	\N	\N	50		1	\N	\N	0	2026-04-13 22:37:57.970566	2026-04-13 22:37:58.052053	2026-04-13 22:37:58.051966
36	Task2 测试项目	1	P20260413001					\N	10	0	0	3	19	50		1	\N	\N	0	2026-04-13 21:48:02.323794	2026-04-13 21:48:48.833647	2026-04-13 21:48:48.833421
37	seq test	0	P20260413002					\N	0	0	0	\N	\N	50		1	\N	\N	0	2026-04-13 21:48:59.64442	2026-04-13 21:48:59.680678	2026-04-13 21:48:59.680563
38	Fix测试-字符串int	1	P20260413003					\N	12	0	0	3	19	50		1	\N	\N	0	2026-04-13 22:05:38.68587	2026-04-13 22:05:38.685873	\N
39	Fix测试-null	1	P20260413004					\N	0	0	0	3	\N	50		1	\N	\N	0	2026-04-13 22:07:27.996443	2026-04-13 22:07:28.01495	\N
40	race2	1	P20260413005					\N	0	0	0	\N	\N	50		1	\N	\N	0	2026-04-13 22:08:58.147233	2026-04-13 22:08:58.147236	\N
41	race5	1	P20260413006					\N	0	0	0	\N	\N	50		1	\N	\N	0	2026-04-13 22:08:58.162103	2026-04-13 22:08:58.162107	\N
45	race4	1	P20260413007					\N	0	0	0	\N	\N	50		1	\N	\N	0	2026-04-13 22:08:58.166059	2026-04-13 22:08:58.16606	\N
48	race1	1	P20260413008					\N	0	0	0	\N	\N	50		1	\N	\N	0	2026-04-13 22:08:58.168221	2026-04-13 22:08:58.168222	\N
50	race-seq1	1	P20260413009					\N	0	0	0	\N	\N	50		1	\N	\N	0	2026-04-13 22:09:36.24888	2026-04-13 22:09:36.248884	\N
51	race-seq2	1	P20260413010					\N	0	0	0	\N	\N	50		1	\N	\N	0	2026-04-13 22:09:36.265876	2026-04-13 22:09:36.265878	\N
52	race-seq3	1	P20260413011					\N	0	0	0	\N	\N	50		1	\N	\N	0	2026-04-13 22:09:36.282741	2026-04-13 22:09:36.282742	\N
53	race-seq4	1	P20260413012					\N	0	0	0	\N	\N	50		1	\N	\N	0	2026-04-13 22:09:36.300117	2026-04-13 22:09:36.30012	\N
54	race-seq5	1	P20260413013					\N	0	0	0	\N	\N	50		1	\N	\N	0	2026-04-13 22:09:36.316851	2026-04-13 22:09:36.316853	\N
55	冒烟测试项目-001	1	P20260413014					\N	2	0	20	\N	\N	50		1	\N	\N	0	2026-04-13 22:37:57.844806	2026-04-13 22:37:58.008478	2026-04-13 22:37:58.008284
56	冒烟并发-1	1	P20260413015					\N	0	0	0	\N	\N	50		1	\N	\N	0	2026-04-13 22:37:57.937392	2026-04-13 22:37:58.029102	2026-04-13 22:37:58.028995
57	冒烟并发-2	1	P20260413016					\N	0	0	0	\N	\N	50		1	\N	\N	0	2026-04-13 22:37:57.953626	2026-04-13 22:37:58.040799	2026-04-13 22:37:58.040701
59	任务2冒烟	1	P20260413018					\N	0	0	0	\N	\N	50		1	\N	\N	0	2026-04-13 23:08:32.150458	2026-04-13 23:08:32.27735	2026-04-13 23:08:32.277042
\.


--
-- Data for Name: recordings; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.recordings (id, device_id, personnel_id, call_type, duration, start_time, over_time, file_name, file_size, tag, status, created_at, updated_at, project_id) FROM stdin;
3926	10826	\N	0	2	2026-04-14 08:00:00	\N	20260414004737548603.mp3	519		1	2026-04-14 08:47:37.549311	2026-04-14 08:47:37.549312	35
1013	\N	\N	2	\N	2022-12-05 14:22:49	2022-12-05 14:22:49	1670221385qVoo.mp3	\N		1	2022-12-05 06:30:01	2022-12-05 06:30:01	17
1014	\N	\N	2	1	2022-12-05 14:22:49	2022-12-05 14:22:50	1670221386paWV.mp3	\N		1	2022-12-05 06:30:01	2022-12-05 06:30:01	17
1015	\N	\N	2	\N	2022-12-05 14:22:51	2022-12-05 14:22:51	1670221386f19s.mp3	\N		1	2022-12-05 06:30:01	2022-12-05 06:30:01	17
1016	\N	\N	2	\N	2022-12-05 14:22:51	2022-12-05 14:22:51	16702213875kbH.mp3	\N		1	2022-12-05 06:30:01	2022-12-05 06:30:01	17
1017	\N	\N	2	\N	2022-12-05 14:22:51	2022-12-05 14:22:51	16702213872NrL.mp3	\N		1	2022-12-05 06:30:01	2022-12-05 06:30:01	17
1018	\N	\N	2	1	2022-12-05 14:22:51	2022-12-05 14:22:52	1670221387hX03.mp3	\N		1	2022-12-05 06:30:01	2022-12-05 06:30:01	17
1019	\N	\N	2	\N	2022-12-05 14:22:53	2022-12-05 14:22:53	1670221388BbUV.mp3	\N		1	2022-12-05 06:30:01	2022-12-05 06:30:01	17
1020	\N	\N	2	\N	2022-12-05 14:22:53	2022-12-05 14:22:53	1670221388Ff2H.mp3	\N		1	2022-12-05 06:30:01	2022-12-05 06:30:01	17
1021	\N	\N	2	\N	2022-12-05 14:22:53	2022-12-05 14:22:53	1670221389jxu3.mp3	\N		1	2022-12-05 06:30:01	2022-12-05 06:30:01	17
1022	\N	\N	2	\N	2022-12-05 14:22:53	2022-12-05 14:22:53	1670221389OEB1.mp3	\N		1	2022-12-05 06:30:01	2022-12-05 06:30:01	17
1023	\N	\N	2	\N	2022-12-05 14:22:54	2022-12-05 14:22:54	1670221390eW1N.mp3	\N		1	2022-12-05 06:30:01	2022-12-05 06:30:01	17
1024	\N	\N	2	7	2022-12-05 14:23:30	2022-12-05 14:23:37	1670221432Z61h.mp3	\N		1	2022-12-05 06:30:01	2022-12-05 06:30:01	17
1025	\N	\N	2	1	2022-12-05 14:23:49	2022-12-05 14:23:50	1670221446OLNN.mp3	\N		1	2022-12-05 06:30:01	2022-12-05 06:30:01	17
1026	\N	\N	2	\N	2022-12-05 14:23:57	2022-12-05 14:23:57	1670221453dxAo.mp3	\N		1	2022-12-05 06:30:01	2022-12-05 06:30:01	17
1027	\N	\N	2	\N	2022-12-05 14:23:58	2022-12-05 14:23:58	1670221453xMr7.mp3	\N		1	2022-12-05 06:30:01	2022-12-05 06:30:01	17
1028	\N	\N	2	\N	2022-12-05 22:03:11	2022-12-05 22:03:11	1670248992MWR8.mp3	\N		1	2022-12-05 14:10:02	2022-12-05 14:10:02	17
1343	\N	\N	2	1	2023-04-21 10:52:02	2023-04-21 10:52:03	1682045529n9UI.mp3	\N		1	2023-04-24 12:00:01	2023-04-24 12:00:01	17
1344	\N	\N	2	1	2023-04-21 10:52:07	2023-04-21 10:52:08	16820455348m2s.mp3	\N		1	2023-04-24 12:00:01	2023-04-24 12:00:01	17
1345	\N	\N	2	1	2023-04-21 10:52:21	2023-04-21 10:52:22	1682045548nPzZ.mp3	\N		1	2023-04-24 12:00:01	2023-04-24 12:00:01	17
1346	\N	\N	2	1	2023-04-21 10:52:25	2023-04-21 10:52:26	1682045552fBan.mp3	\N		1	2023-04-24 12:00:01	2023-04-24 12:00:01	17
1347	\N	\N	2	1	2023-04-21 10:54:20	2023-04-21 10:54:21	16820456674QUq.mp3	\N		1	2023-04-24 12:00:01	2023-04-24 12:00:01	17
1348	\N	\N	2	1	2023-04-21 10:54:32	2023-04-21 10:54:33	1682045685A6I9.mp3	\N		1	2023-04-24 12:00:01	2023-04-24 12:00:01	17
1349	\N	\N	2	1	2023-04-21 10:55:15	2023-04-21 10:55:16	1682045721Ggs4.mp3	\N		1	2023-04-24 12:00:01	2023-04-24 12:00:01	17
1350	\N	\N	2	1	2023-04-21 10:55:40	2023-04-21 10:55:41	1682045746Lk5Z.mp3	\N		1	2023-04-24 12:00:01	2023-04-24 12:00:01	17
1351	\N	\N	2	1	2023-04-21 10:55:41	2023-04-21 10:55:42	1682045748l0Kk.mp3	\N		1	2023-04-24 12:00:01	2023-04-24 12:00:01	17
1352	\N	\N	2	1	2023-04-21 10:57:29	2023-04-21 10:57:30	16820458566yk5.mp3	\N		1	2023-04-24 12:00:01	2023-04-24 12:00:01	17
1353	\N	\N	2	1	2023-04-21 10:57:31	2023-04-21 10:57:32	1682045858bdR9.mp3	\N		1	2023-04-24 12:00:01	2023-04-24 12:00:01	17
1354	\N	\N	2	1	2023-04-21 10:57:38	2023-04-21 10:57:39	1682045865vCio.mp3	\N		1	2023-04-24 12:00:01	2023-04-24 12:00:01	17
1355	\N	\N	2	1	2023-04-21 10:58:10	2023-04-21 10:58:11	1682045896bdxM.mp3	\N		1	2023-04-24 12:00:01	2023-04-24 12:00:01	17
1356	\N	\N	2	1	2023-04-21 11:01:23	2023-04-21 11:01:24	1682046089M8or.mp3	\N		1	2023-04-24 12:00:01	2023-04-24 12:00:01	17
1357	\N	\N	2	1	2023-04-21 11:02:28	2023-04-21 11:02:29	1682046154l4hl.mp3	\N		1	2023-04-24 12:00:01	2023-04-24 12:00:01	17
1358	\N	\N	2	1	2023-04-21 11:02:45	2023-04-21 11:02:46	1682046171WpEv.mp3	\N		1	2023-04-24 12:00:01	2023-04-24 12:00:01	17
1359	\N	\N	2	1	2023-04-21 11:03:16	2023-04-21 11:03:17	16820462024Hd7.mp3	\N		1	2023-04-24 12:00:01	2023-04-24 12:00:01	17
1360	\N	\N	2	1	2023-04-21 11:03:20	2023-04-21 11:03:21	1682046207puNq.mp3	\N		1	2023-04-24 12:00:01	2023-04-24 12:00:01	17
1361	\N	\N	2	2	2023-04-21 11:03:55	2023-04-21 11:03:57	1682046242Z0Hq.mp3	\N		1	2023-04-24 12:00:01	2023-04-24 12:00:01	17
1362	\N	\N	2	1	2023-04-21 11:04:26	2023-04-21 11:04:27	1682046273CJOp.mp3	\N		1	2023-04-24 12:00:01	2023-04-24 12:00:01	17
1363	\N	\N	2	1	2023-04-21 11:04:48	2023-04-21 11:04:49	1682046294Fezo.mp3	\N		1	2023-04-24 12:00:01	2023-04-24 12:00:01	17
1364	\N	\N	2	1	2023-04-21 11:05:17	2023-04-21 11:05:18	16820463232nOF.mp3	\N		1	2023-04-24 12:00:01	2023-04-24 12:00:01	17
1365	\N	\N	2	1	2023-04-21 11:45:27	2023-04-21 11:45:28	1682048734XUOv.mp3	\N		1	2023-04-24 12:00:01	2023-04-24 12:00:01	17
1366	\N	\N	2	1	2023-04-21 11:45:29	2023-04-21 11:45:30	1682048736vnTH.mp3	\N		1	2023-04-24 12:00:01	2023-04-24 12:00:01	17
1367	\N	\N	2	1	2023-04-21 11:46:37	2023-04-21 11:46:38	1682048804RXFE.mp3	\N		1	2023-04-24 12:00:01	2023-04-24 12:00:01	17
1368	\N	\N	2	\N	2023-04-21 11:48:14	2023-04-21 11:48:14	1682048899zb6z.mp3	\N		1	2023-04-24 12:00:01	2023-04-24 12:00:01	17
1369	\N	\N	2	\N	2023-04-21 11:51:00	2023-04-21 11:51:00	1682049066WTn1.mp3	\N		1	2023-04-24 12:00:01	2023-04-24 12:00:01	17
1370	\N	\N	2	\N	2023-04-21 11:51:00	2023-04-21 11:51:00	1682049066YAUC.mp3	\N		1	2023-04-24 12:00:01	2023-04-24 12:00:01	17
1371	\N	\N	2	1	2023-04-21 11:51:16	2023-04-21 11:51:17	1682049083gr8b.mp3	\N		1	2023-04-24 12:00:01	2023-04-24 12:00:01	17
1372	\N	\N	2	1	2023-04-21 11:51:32	2023-04-21 11:51:33	1682049099HIvA.mp3	\N		1	2023-04-24 12:00:01	2023-04-24 12:00:01	17
1373	\N	\N	2	1	2023-04-21 11:52:30	2023-04-21 11:52:31	1682049157RGKH.mp3	\N		1	2023-04-24 12:00:01	2023-04-24 12:00:01	17
1374	\N	\N	2	1	2023-04-21 11:53:38	2023-04-21 11:53:39	1682049225ZgHw.mp3	\N		1	2023-04-24 12:00:01	2023-04-24 12:00:01	17
1375	\N	\N	2	1	2023-04-21 11:53:40	2023-04-21 11:53:41	1682049227ONXR.mp3	\N		1	2023-04-24 12:00:01	2023-04-24 12:00:01	17
1376	\N	\N	2	1	2023-04-21 12:13:51	2023-04-21 12:13:52	1682050437yJ14.mp3	\N		1	2023-04-24 12:00:01	2023-04-24 12:00:01	17
1377	\N	\N	2	1	2023-04-21 13:38:57	2023-04-21 13:38:58	1682055544n9Un.mp3	\N		1	2023-04-24 12:00:01	2023-04-24 12:00:01	17
1378	\N	\N	2	1	2023-04-21 14:01:06	2023-04-21 14:01:07	168205687384e6.mp3	\N		1	2023-04-24 12:00:01	2023-04-24 12:00:01	17
1379	\N	\N	2	1	2023-04-21 14:07:51	2023-04-21 14:07:52	1682057278cnYN.mp3	\N		1	2023-04-24 12:00:01	2023-04-24 12:00:01	17
1380	\N	\N	2	1	2023-04-21 14:09:21	2023-04-21 14:09:22	16820573678Bq5.mp3	\N		1	2023-04-24 12:00:01	2023-04-24 12:00:01	17
1381	\N	\N	2	\N	2023-04-21 14:16:28	2023-04-21 14:16:28	1682057794Gcc1.mp3	\N		1	2023-04-24 12:00:01	2023-04-24 12:00:01	17
1382	\N	\N	2	1	2023-04-21 14:16:45	2023-04-21 14:16:46	1682057811Dnnz.mp3	\N		1	2023-04-24 12:00:01	2023-04-24 12:00:01	17
1383	\N	\N	2	\N	2023-04-21 14:17:58	2023-04-21 14:17:58	16820578845euJ.mp3	\N		1	2023-04-24 12:00:01	2023-04-24 12:00:01	17
1384	\N	\N	2	1	2023-04-21 14:22:19	2023-04-21 14:22:20	1682058147mWx9.mp3	\N		1	2023-04-24 12:00:01	2023-04-24 12:00:01	17
1385	\N	\N	2	1	2023-04-21 14:58:39	2023-04-21 14:58:40	1682060326n73b.mp3	\N		1	2023-04-24 12:00:01	2023-04-24 12:00:01	17
1386	\N	\N	2	\N	2023-04-21 15:01:19	2023-04-21 15:01:19	1682060485qzJ6.mp3	\N		1	2023-04-24 12:00:01	2023-04-24 12:00:01	17
1387	\N	\N	2	1	2023-04-22 04:45:39	2023-04-22 04:45:40	1682109946I4dL.mp3	\N		1	2023-04-24 12:00:01	2023-04-24 12:00:01	17
1388	\N	\N	2	1	2023-04-22 07:06:15	2023-04-22 07:06:16	1682118383AXev.mp3	\N		1	2023-04-24 12:00:01	2023-04-24 12:00:01	17
1389	\N	\N	2	1	2023-04-26 09:20:06	2023-04-26 09:20:07	1682472013gfas.mp3	\N		1	2023-04-26 01:30:01	2023-04-26 01:30:01	17
1390	\N	\N	2	1	2023-04-26 09:20:24	2023-04-26 09:20:25	1682472031Um0r.mp3	\N		1	2023-04-26 01:30:01	2023-04-26 01:30:01	17
1391	\N	\N	2	1	2023-04-26 09:35:30	2023-04-26 09:35:31	16824729370gVL.mp3	\N		1	2023-04-26 01:40:01	2023-04-26 01:40:01	17
1392	\N	\N	2	1	2023-04-26 09:52:36	2023-04-26 09:52:37	1682473964Svp1.mp3	\N		1	2023-04-26 02:00:01	2023-04-26 02:00:01	17
1393	\N	\N	2	\N	2023-04-26 09:54:45	2023-04-26 09:54:45	1682474092sifQ.mp3	\N		1	2023-04-26 02:00:01	2023-04-26 02:00:01	17
1394	\N	\N	2	1	2023-04-26 09:55:15	2023-04-26 09:55:16	1682474122PYMq.mp3	\N		1	2023-04-26 02:00:01	2023-04-26 02:00:01	17
1395	\N	\N	2	1	2023-04-26 09:55:42	2023-04-26 09:55:43	1682474149Djn6.mp3	\N		1	2023-04-26 02:00:01	2023-04-26 02:00:01	17
1396	\N	\N	2	1	2023-04-26 10:00:10	2023-04-26 10:00:11	1682474417J4bX.mp3	\N		1	2023-04-26 02:10:01	2023-04-26 02:10:01	17
1397	\N	\N	2	1	2023-04-26 10:01:24	2023-04-26 10:01:25	1682474491uDtm.mp3	\N		1	2023-04-26 02:10:01	2023-04-26 02:10:01	17
1398	\N	\N	2	\N	2023-04-26 10:01:43	2023-04-26 10:01:43	1682474510XDxo.mp3	\N		1	2023-04-26 02:10:01	2023-04-26 02:10:01	17
1399	\N	\N	2	1	2023-04-26 10:12:42	2023-04-26 10:12:43	1682475169ACEG.mp3	\N		1	2023-04-26 02:20:02	2023-04-26 02:20:02	17
1400	\N	\N	2	1	2023-04-26 10:12:47	2023-04-26 10:12:48	16824751743BFR.mp3	\N		1	2023-04-26 02:20:02	2023-04-26 02:20:02	17
1401	\N	\N	2	1	2023-04-26 10:19:53	2023-04-26 10:19:54	1682475601w7EL.mp3	\N		1	2023-04-26 02:20:02	2023-04-26 02:20:02	17
1402	\N	\N	2	1	2023-04-26 10:20:07	2023-04-26 10:20:08	1682475615IHin.mp3	\N		1	2023-04-26 02:30:01	2023-04-26 02:30:01	17
1403	\N	\N	2	1	2023-04-26 12:13:42	2023-04-26 12:13:43	16824824293WsO.mp3	\N		1	2023-04-26 04:20:02	2023-04-26 04:20:02	17
1404	\N	\N	2	1	2023-04-26 12:19:18	2023-04-26 12:19:19	1682482765wNPW.mp3	\N		1	2023-04-26 04:20:02	2023-04-26 04:20:02	17
1405	\N	\N	2	1	2023-04-26 12:24:24	2023-04-26 12:24:25	1682483071Np70.mp3	\N		1	2023-04-26 04:30:02	2023-04-26 04:30:02	17
1406	\N	\N	2	1	2023-04-26 12:28:57	2023-04-26 12:28:58	1682483345rEqT.mp3	\N		1	2023-04-26 04:30:02	2023-04-26 04:30:02	17
1407	\N	\N	2	1	2023-04-26 12:29:30	2023-04-26 12:29:31	1682483377a78J.mp3	\N		1	2023-04-26 04:30:02	2023-04-26 04:30:02	17
1408	\N	\N	2	1	2023-04-26 12:29:42	2023-04-26 12:29:43	1682483389Ppxt.mp3	\N		1	2023-04-26 04:30:02	2023-04-26 04:30:02	17
1409	\N	\N	2	1	2023-04-26 12:30:02	2023-04-26 12:30:03	1682483410wBY0.mp3	\N		1	2023-04-26 04:40:02	2023-04-26 04:40:02	17
1410	\N	\N	2	1	2023-04-26 12:36:30	2023-04-26 12:36:31	1682483798aSHy.mp3	\N		1	2023-04-26 04:40:02	2023-04-26 04:40:02	17
1411	\N	\N	2	1	2023-04-26 12:38:00	2023-04-26 12:38:01	16824838876Y8S.mp3	\N		1	2023-04-26 04:40:02	2023-04-26 04:40:02	17
1412	\N	\N	2	1	2023-04-26 12:40:04	2023-04-26 12:40:05	1682484012QBh2.mp3	\N		1	2023-04-26 04:50:02	2023-04-26 04:50:02	17
1413	\N	\N	2	1	2023-04-26 12:40:06	2023-04-26 12:40:07	1682484014aT0F.mp3	\N		1	2023-04-26 04:50:02	2023-04-26 04:50:02	17
1440	\N	\N	2	1	2023-05-10 09:00:48	2023-05-10 09:00:49	1683680458A9Xr.mp3	\N		1	2023-05-10 01:10:02	2023-05-10 01:10:02	17
1441	\N	\N	2	1	2023-05-10 09:03:40	2023-05-10 09:03:41	1683680630Wkmh.mp3	\N		1	2023-05-10 01:10:02	2023-05-10 01:10:02	17
1442	\N	\N	2	1	2023-05-10 09:03:50	2023-05-10 09:03:51	1683680639DIvb.mp3	\N		1	2023-05-10 01:10:02	2023-05-10 01:10:02	17
1443	\N	\N	2	1	2023-05-10 09:25:16	2023-05-10 09:25:17	1683681926LRUm.mp3	\N		1	2023-05-10 01:30:02	2023-05-10 01:30:02	17
1444	\N	\N	2	1	2023-05-10 09:26:49	2023-05-10 09:26:50	1683682018oeBc.mp3	\N		1	2023-05-10 01:30:02	2023-05-10 01:30:02	17
1445	\N	\N	2	1	2023-05-10 09:28:00	2023-05-10 09:28:01	16836820907ohA.mp3	\N		1	2023-05-10 01:30:02	2023-05-10 01:30:02	17
1446	\N	\N	2	1	2023-05-10 09:33:07	2023-05-10 09:33:08	168368239625t9.mp3	\N		1	2023-05-10 01:40:01	2023-05-10 01:40:01	17
1447	\N	\N	2	1	2023-05-10 09:33:33	2023-05-10 09:33:34	1683682422ivWM.mp3	\N		1	2023-05-10 01:40:01	2023-05-10 01:40:01	17
1448	\N	\N	2	1	2023-05-16 06:37:50	2023-05-16 06:37:51	1684190281X4In.mp3	\N		1	2023-05-15 22:40:04	2023-05-15 22:40:04	17
1465	\N	\N	2	\N	2023-05-18 12:39:18	2023-05-18 12:39:18	1684384759Vphy.mp3	\N		1	2023-05-18 04:40:05	2023-05-18 04:40:05	19
1466	\N	\N	2	\N	2023-05-18 12:43:16	2023-05-18 12:43:16	168438499741Cp.mp3	\N		1	2023-05-18 04:50:05	2023-05-18 04:50:05	19
1479	\N	\N	2	\N	2023-05-22 17:57:07	2023-05-22 17:57:07	168474942886yq.mp3	\N		1	2023-05-22 10:00:05	2023-05-22 10:00:05	19
1480	\N	\N	2	\N	2023-05-22 17:57:09	2023-05-22 17:57:09	1684749429viNv.mp3	\N		1	2023-05-22 10:00:05	2023-05-22 10:00:05	19
1481	\N	\N	2	\N	2023-05-22 17:57:15	2023-05-22 17:57:15	1684749436qFhw.mp3	\N		1	2023-05-22 10:00:05	2023-05-22 10:00:05	19
1482	\N	\N	2	1	2023-05-22 17:57:34	2023-05-22 17:57:35	1684749456xWF0.mp3	\N		1	2023-05-22 10:00:05	2023-05-22 10:00:05	19
1483	\N	\N	2	3	2023-05-22 17:57:36	2023-05-22 17:57:39	1684749460f62q.mp3	\N		1	2023-05-22 10:00:05	2023-05-22 10:00:05	19
1527	\N	\N	2	1	2023-06-07 11:31:09	2023-06-07 11:31:10	1686108671gIiD.mp3	\N		1	2023-06-07 03:40:05	2023-06-07 03:40:05	19
244	\N	\N	2	5	2022-11-02 16:14:48	2022-11-02 16:14:53	16673768943XDP.mp3	\N		1	2022-11-02 08:20:02	2022-11-02 08:20:02	35
245	\N	\N	2	11	2022-11-02 16:15:13	2022-11-02 16:15:24	1667376924QFp4.mp3	\N		1	2022-11-02 08:20:02	2022-11-02 08:20:02	35
246	\N	\N	2	1	2022-11-02 16:15:34	2022-11-02 16:15:35	1667376935J0xS.mp3	\N		1	2022-11-02 08:20:02	2022-11-02 08:20:02	35
247	\N	\N	2	11	2022-11-02 16:15:35	2022-11-02 16:15:46	1667376947XfUs.mp3	\N		1	2022-11-02 08:20:02	2022-11-02 08:20:02	35
248	\N	\N	2	1	2022-11-02 16:25:41	2022-11-02 16:25:42	1667377543GBk1.mp3	\N		1	2022-11-02 08:30:01	2022-11-02 08:30:01	35
249	\N	\N	2	2	2022-11-02 17:03:07	2022-11-02 17:03:09	1667379790Pqkd.mp3	\N		1	2022-11-02 09:10:02	2022-11-02 09:10:02	35
250	\N	\N	2	2	2022-11-02 17:03:20	2022-11-02 17:03:22	16673798034FJP.mp3	\N		1	2022-11-02 09:10:02	2022-11-02 09:10:02	35
251	\N	\N	2	1	2022-11-02 17:03:33	2022-11-02 17:03:34	1667379815nkRG.mp3	\N		1	2022-11-02 09:10:02	2022-11-02 09:10:02	35
252	\N	\N	2	2	2022-11-02 17:03:42	2022-11-02 17:03:44	16673798246oZ1.mp3	\N		1	2022-11-02 09:10:02	2022-11-02 09:10:02	35
253	\N	\N	2	1	2022-11-02 17:03:47	2022-11-02 17:03:48	1667379829iVCO.mp3	\N		1	2022-11-02 09:10:02	2022-11-02 09:10:02	35
254	\N	\N	2	\N	2022-11-02 17:03:56	2022-11-02 17:03:56	16673798372mgh.mp3	\N		1	2022-11-02 09:10:02	2022-11-02 09:10:02	35
255	\N	\N	2	3	2022-11-02 17:04:00	2022-11-02 17:04:03	16673798433S88.mp3	\N		1	2022-11-02 09:10:02	2022-11-02 09:10:02	35
256	\N	\N	2	4	2022-11-02 17:04:06	2022-11-02 17:04:10	1667379851w97O.mp3	\N		1	2022-11-02 09:10:02	2022-11-02 09:10:02	35
302	\N	\N	2	6	2022-11-02 17:20:43	2022-11-02 17:20:49	1667380850ulRO.mp3	\N		1	2022-11-02 09:30:01	2022-11-02 09:30:01	35
303	\N	\N	2	8	2022-11-02 17:20:50	2022-11-02 17:20:58	1667380858LeDg.mp3	\N		1	2022-11-02 09:30:01	2022-11-02 09:30:01	35
304	\N	\N	2	1	2022-11-02 17:21:03	2022-11-02 17:21:04	1667380865QOk0.mp3	\N		1	2022-11-02 09:30:01	2022-11-02 09:30:01	35
305	\N	\N	2	2	2022-11-02 17:21:12	2022-11-02 17:21:14	1667380874kawn.mp3	\N		1	2022-11-02 09:30:01	2022-11-02 09:30:01	35
333	\N	\N	2	11	2022-11-05 13:32:04	2022-11-05 13:32:15	1667626336Cd8L.mp3	\N		1	2022-11-05 05:40:01	2022-11-05 05:40:01	35
334	\N	\N	2	1	2022-11-05 13:32:22	2022-11-05 13:32:23	1667626344KYYX.mp3	\N		1	2022-11-05 05:40:01	2022-11-05 05:40:01	35
335	\N	\N	2	16	2022-11-05 13:32:25	2022-11-05 13:32:41	1667626362Z4rf.mp3	\N		1	2022-11-05 05:40:01	2022-11-05 05:40:01	35
336	\N	\N	2	2	2022-11-05 13:32:43	2022-11-05 13:32:45	1667626366N0qS.mp3	\N		1	2022-11-05 05:40:01	2022-11-05 05:40:01	35
337	\N	\N	2	\N	2022-11-05 13:40:58	2022-11-05 13:40:58	1667626859FvvC.mp3	\N		1	2022-11-05 05:50:01	2022-11-05 05:50:01	35
338	\N	\N	2	2	2022-11-05 13:46:07	2022-11-05 13:46:09	1667627170KAjp.mp3	\N		1	2022-11-05 05:50:01	2022-11-05 05:50:01	35
339	\N	\N	2	22	2022-11-05 13:46:10	2022-11-05 13:46:32	1667627193YxUv.mp3	\N		1	2022-11-05 05:50:01	2022-11-05 05:50:01	35
340	\N	\N	2	4	2022-11-05 13:46:57	2022-11-05 13:47:01	1667627222y0k5.mp3	\N		1	2022-11-05 05:50:01	2022-11-05 05:50:01	35
341	\N	\N	2	1	2022-11-05 13:47:03	2022-11-05 13:47:04	1667627225f7Sv.mp3	\N		1	2022-11-05 05:50:01	2022-11-05 05:50:01	35
342	\N	\N	2	1	2022-11-05 13:47:04	2022-11-05 13:47:05	1667627226c9f2.mp3	\N		1	2022-11-05 05:50:01	2022-11-05 05:50:01	35
343	\N	\N	2	2	2022-11-05 13:53:17	2022-11-05 13:53:19	166762760064t4.mp3	\N		1	2022-11-05 06:00:02	2022-11-05 06:00:02	35
344	\N	\N	2	1	2022-11-05 13:53:24	2022-11-05 13:53:25	166762760747Zq.mp3	\N		1	2022-11-05 06:00:02	2022-11-05 06:00:02	35
345	\N	\N	2	2	2022-11-05 13:53:27	2022-11-05 13:53:29	1667627610FIex.mp3	\N		1	2022-11-05 06:00:02	2022-11-05 06:00:02	35
346	\N	\N	2	2	2022-11-05 13:53:56	2022-11-05 13:53:58	1667627639FVZT.mp3	\N		1	2022-11-05 06:00:02	2022-11-05 06:00:02	35
347	\N	\N	2	2	2022-11-05 13:54:12	2022-11-05 13:54:14	1667627655DH8U.mp3	\N		1	2022-11-05 06:00:02	2022-11-05 06:00:02	35
348	\N	\N	2	2	2022-11-05 13:54:23	2022-11-05 13:54:25	1667627666oVOU.mp3	\N		1	2022-11-05 06:00:02	2022-11-05 06:00:02	35
349	\N	\N	2	1	2022-11-05 13:54:40	2022-11-05 13:54:41	16676276824guv.mp3	\N		1	2022-11-05 06:00:02	2022-11-05 06:00:02	35
350	\N	\N	2	1	2022-11-05 13:54:41	2022-11-05 13:54:42	1667627683DNe3.mp3	\N		1	2022-11-05 06:00:02	2022-11-05 06:00:02	35
351	\N	\N	2	\N	2022-11-05 13:55:06	2022-11-05 13:55:06	1667627707qwgJ.mp3	\N		1	2022-11-05 06:00:02	2022-11-05 06:00:02	35
352	\N	\N	2	14	2022-11-05 13:54:52	2022-11-05 13:55:06	1667627707nzXw.mp3	\N		1	2022-11-05 06:00:02	2022-11-05 06:00:02	35
378	\N	\N	2	8	2022-11-05 13:57:14	2022-11-05 13:57:22	1667627842tMtn.mp3	\N		1	2022-11-05 06:00:02	2022-11-05 06:00:02	35
379	\N	\N	2	4	2022-11-05 13:57:23	2022-11-05 13:57:27	1667627848fyeQ.mp3	\N		1	2022-11-05 06:00:02	2022-11-05 06:00:02	35
380	\N	\N	2	3	2022-11-05 13:57:34	2022-11-05 13:57:37	1667627857HFTD.mp3	\N		1	2022-11-05 06:00:02	2022-11-05 06:00:02	35
381	\N	\N	2	1	2022-11-05 13:57:51	2022-11-05 13:57:52	1667627872wNxs.mp3	\N		1	2022-11-05 06:00:02	2022-11-05 06:00:02	35
382	\N	\N	2	4	2022-11-05 13:57:54	2022-11-05 13:57:58	1667627878klf7.mp3	\N		1	2022-11-05 06:00:02	2022-11-05 06:00:02	35
383	\N	\N	2	1	2022-11-05 13:57:59	2022-11-05 13:58:00	16676278808ErD.mp3	\N		1	2022-11-05 06:00:02	2022-11-05 06:00:02	35
384	\N	\N	2	\N	2022-11-05 13:58:01	2022-11-05 13:58:01	1667627881pdD0.mp3	\N		1	2022-11-05 06:00:02	2022-11-05 06:00:02	35
385	\N	\N	2	\N	2022-11-05 13:58:02	2022-11-05 13:58:02	1667627883M4Mz.mp3	\N		1	2022-11-05 06:00:02	2022-11-05 06:00:02	35
386	\N	\N	2	\N	2022-11-05 13:58:03	2022-11-05 13:58:03	1667627884lBXJ.mp3	\N		1	2022-11-05 06:00:02	2022-11-05 06:00:02	35
387	\N	\N	2	\N	2022-11-05 13:58:05	2022-11-05 13:58:05	16676278868wvD.mp3	\N		1	2022-11-05 06:00:02	2022-11-05 06:00:02	35
388	\N	\N	2	\N	2022-11-05 13:58:07	2022-11-05 13:58:07	1667627887hYmh.mp3	\N		1	2022-11-05 06:00:02	2022-11-05 06:00:02	35
389	\N	\N	2	1	2022-11-05 13:58:10	2022-11-05 13:58:11	1667627891Ioa8.mp3	\N		1	2022-11-05 06:00:02	2022-11-05 06:00:02	35
390	\N	\N	2	\N	2022-11-05 13:58:12	2022-11-05 13:58:12	16676278932cDR.mp3	\N		1	2022-11-05 06:00:02	2022-11-05 06:00:02	35
391	\N	\N	2	\N	2022-11-05 13:58:15	2022-11-05 13:58:15	1667627895Lih2.mp3	\N		1	2022-11-05 06:00:02	2022-11-05 06:00:02	35
392	\N	\N	2	\N	2022-11-05 13:58:17	2022-11-05 13:58:17	16676278976jxg.mp3	\N		1	2022-11-05 06:00:02	2022-11-05 06:00:02	35
393	\N	\N	2	3	2022-11-05 13:58:23	2022-11-05 13:58:26	1667627907Ab47.mp3	\N		1	2022-11-05 06:00:02	2022-11-05 06:00:02	35
394	\N	\N	2	2	2022-11-05 13:58:29	2022-11-05 13:58:31	1667627911kjV6.mp3	\N		1	2022-11-05 06:00:02	2022-11-05 06:00:02	35
395	\N	\N	2	1	2022-11-05 13:58:39	2022-11-05 13:58:40	1667627920b7f3.mp3	\N		1	2022-11-05 06:00:02	2022-11-05 06:00:02	35
396	\N	\N	2	6	2022-11-05 13:58:40	2022-11-05 13:58:46	16676279272hXQ.mp3	\N		1	2022-11-05 06:00:02	2022-11-05 06:00:02	35
397	\N	\N	2	4	2022-11-05 13:58:48	2022-11-05 13:58:52	1667627932OBO9.mp3	\N		1	2022-11-05 06:00:02	2022-11-05 06:00:02	35
398	\N	\N	2	1	2022-11-05 13:58:57	2022-11-05 13:58:58	1667627938greS.mp3	\N		1	2022-11-05 06:00:02	2022-11-05 06:00:02	35
399	\N	\N	2	2	2022-11-05 13:58:58	2022-11-05 13:59:00	1667627940GG28.mp3	\N		1	2022-11-05 06:00:02	2022-11-05 06:00:02	35
400	\N	\N	2	6	2022-11-05 13:59:21	2022-11-05 13:59:27	1667627967rSsr.mp3	\N		1	2022-11-05 06:00:02	2022-11-05 06:00:02	35
401	\N	\N	2	\N	2022-11-05 14:01:18	2022-11-05 14:01:18	1667628079hfLo.mp3	\N		1	2022-11-05 06:10:01	2022-11-05 06:10:01	35
402	\N	\N	2	4	2022-11-05 14:01:19	2022-11-05 14:01:23	1667628084TRSS.mp3	\N		1	2022-11-05 06:10:01	2022-11-05 06:10:01	35
403	\N	\N	2	2	2022-11-05 14:01:29	2022-11-05 14:01:31	1667628092qqUO.mp3	\N		1	2022-11-05 06:10:01	2022-11-05 06:10:01	35
404	\N	\N	2	14	2022-11-05 14:01:37	2022-11-05 14:01:51	1667628112u0cZ.mp3	\N		1	2022-11-05 06:10:01	2022-11-05 06:10:01	35
405	\N	\N	2	\N	2022-11-05 14:04:06	2022-11-05 14:04:06	1667628247x9S8.mp3	\N		1	2022-11-05 06:10:01	2022-11-05 06:10:01	35
406	\N	\N	2	1	2022-11-05 14:04:08	2022-11-05 14:04:09	1667628249Tmre.mp3	\N		1	2022-11-05 06:10:01	2022-11-05 06:10:01	35
407	\N	\N	2	1	2022-11-05 14:05:14	2022-11-05 14:05:15	1667628315RAxJ.mp3	\N		1	2022-11-05 06:10:01	2022-11-05 06:10:01	35
408	\N	\N	2	10	2022-11-05 14:05:16	2022-11-05 14:05:26	1667628327lLZ2.mp3	\N		1	2022-11-05 06:10:01	2022-11-05 06:10:01	35
409	\N	\N	2	\N	2022-11-05 14:05:32	2022-11-05 14:05:32	1667628333v4eL.mp3	\N		1	2022-11-05 06:10:01	2022-11-05 06:10:01	35
410	\N	\N	2	3	2022-11-05 14:05:34	2022-11-05 14:05:37	1667628338If5U.mp3	\N		1	2022-11-05 06:10:01	2022-11-05 06:10:01	35
411	\N	\N	2	8	2022-11-05 14:05:40	2022-11-05 14:05:48	1667628349UZiu.mp3	\N		1	2022-11-05 06:10:01	2022-11-05 06:10:01	35
412	\N	\N	2	2	2022-11-05 14:06:20	2022-11-05 14:06:22	1667628383Ejpu.mp3	\N		1	2022-11-05 06:10:01	2022-11-05 06:10:01	35
435	\N	\N	2	13	2022-11-05 14:15:18	2022-11-05 14:15:31	1667628932zMIL.mp3	\N		1	2022-11-05 06:20:02	2022-11-05 06:20:02	35
436	\N	\N	2	2	2022-11-05 14:15:45	2022-11-05 14:15:47	1667628947ulR0.mp3	\N		1	2022-11-05 06:20:02	2022-11-05 06:20:02	35
437	\N	\N	2	7	2022-11-05 14:15:48	2022-11-05 14:15:55	1667628955xxcc.mp3	\N		1	2022-11-05 06:20:02	2022-11-05 06:20:02	35
438	\N	\N	2	3	2022-11-05 14:15:56	2022-11-05 14:15:59	1667628960vANZ.mp3	\N		1	2022-11-05 06:20:02	2022-11-05 06:20:02	35
439	\N	\N	2	4	2022-11-05 14:16:01	2022-11-05 14:16:05	1667628966rz7A.mp3	\N		1	2022-11-05 06:20:02	2022-11-05 06:20:02	35
440	\N	\N	2	11	2022-11-05 14:16:07	2022-11-05 14:16:18	1667628979kdXC.mp3	\N		1	2022-11-05 06:20:02	2022-11-05 06:20:02	35
441	\N	\N	2	5	2022-11-05 14:16:21	2022-11-05 14:16:26	1667628987AvjB.mp3	\N		1	2022-11-05 06:20:02	2022-11-05 06:20:02	35
442	\N	\N	2	5	2022-11-05 14:16:43	2022-11-05 14:16:48	1667629008Ovp9.mp3	\N		1	2022-11-05 06:20:02	2022-11-05 06:20:02	35
443	\N	\N	2	3	2022-11-05 14:16:58	2022-11-05 14:17:01	1667629021Gi5m.mp3	\N		1	2022-11-05 06:20:02	2022-11-05 06:20:02	35
444	\N	\N	2	11	2022-11-05 14:17:03	2022-11-05 14:17:14	1667629035Trjy.mp3	\N		1	2022-11-05 06:20:02	2022-11-05 06:20:02	35
445	\N	\N	2	5	2022-11-05 14:17:16	2022-11-05 14:17:21	1667629042DmkX.mp3	\N		1	2022-11-05 06:20:02	2022-11-05 06:20:02	35
446	\N	\N	2	9	2022-11-05 14:17:25	2022-11-05 14:17:34	1667629054VAc6.mp3	\N		1	2022-11-05 06:20:02	2022-11-05 06:20:02	35
447	\N	\N	2	1	2022-11-05 14:17:36	2022-11-05 14:17:37	1667629058udOd.mp3	\N		1	2022-11-05 06:20:02	2022-11-05 06:20:02	35
448	\N	\N	2	6	2022-11-05 14:17:43	2022-11-05 14:17:49	1667629069LtMz.mp3	\N		1	2022-11-05 06:20:02	2022-11-05 06:20:02	35
449	\N	\N	2	4	2022-11-05 14:17:57	2022-11-05 14:18:01	1667629081HRA4.mp3	\N		1	2022-11-05 06:20:02	2022-11-05 06:20:02	35
450	\N	\N	2	2	2022-11-05 14:18:08	2022-11-05 14:18:10	1667629090KtGx.mp3	\N		1	2022-11-05 06:20:02	2022-11-05 06:20:02	35
451	\N	\N	2	3	2022-11-05 14:18:24	2022-11-05 14:18:27	1667629107urqc.mp3	\N		1	2022-11-05 06:20:02	2022-11-05 06:20:02	35
452	\N	\N	2	3	2022-11-05 14:18:41	2022-11-05 14:18:44	1667629124h5RZ.mp3	\N		1	2022-11-05 06:20:02	2022-11-05 06:20:02	35
453	\N	\N	2	1	2022-11-05 14:18:44	2022-11-05 14:18:45	1667629126PBCk.mp3	\N		1	2022-11-05 06:20:02	2022-11-05 06:20:02	35
454	\N	\N	2	3	2022-11-05 14:18:47	2022-11-05 14:18:50	1667629131MkBA.mp3	\N		1	2022-11-05 06:20:02	2022-11-05 06:20:02	35
455	\N	\N	2	6	2022-11-05 14:18:53	2022-11-05 14:18:59	1667629141Hdu3.mp3	\N		1	2022-11-05 06:20:02	2022-11-05 06:20:02	35
456	\N	\N	2	3	2022-11-05 14:19:03	2022-11-05 14:19:06	1667629147VcbD.mp3	\N		1	2022-11-05 06:20:02	2022-11-05 06:20:02	35
457	\N	\N	2	5	2022-11-05 14:19:08	2022-11-05 14:19:13	1667629154v6wZ.mp3	\N		1	2022-11-05 06:20:02	2022-11-05 06:20:02	35
458	\N	\N	2	4	2022-11-05 14:19:14	2022-11-05 14:19:18	16676291594v9d.mp3	\N		1	2022-11-05 06:20:02	2022-11-05 06:20:02	35
459	\N	\N	2	\N	2022-11-05 14:19:20	2022-11-05 14:19:20	1667629161AiY9.mp3	\N		1	2022-11-05 06:20:02	2022-11-05 06:20:02	35
460	\N	\N	2	4	2022-11-05 14:19:20	2022-11-05 14:19:24	166762916595sd.mp3	\N		1	2022-11-05 06:20:02	2022-11-05 06:20:02	35
461	\N	\N	2	9	2022-11-05 14:19:37	2022-11-05 14:19:46	1667629187teeI.mp3	\N		1	2022-11-05 06:20:02	2022-11-05 06:20:02	35
462	\N	\N	2	2	2022-11-05 14:19:55	2022-11-05 14:19:57	1667629198OSX7.mp3	\N		1	2022-11-05 06:20:02	2022-11-05 06:20:02	35
463	\N	\N	2	3	2022-11-05 14:19:59	2022-11-05 14:20:02	1667629203Isne.mp3	\N		1	2022-11-05 06:30:02	2022-11-05 06:30:02	35
464	\N	\N	2	3	2022-11-05 14:20:02	2022-11-05 14:20:05	16676292053ubY.mp3	\N		1	2022-11-05 06:30:02	2022-11-05 06:30:02	35
465	\N	\N	2	6	2022-11-05 14:20:18	2022-11-05 14:20:24	1667629225AK5C.mp3	\N		1	2022-11-05 06:30:02	2022-11-05 06:30:02	35
466	\N	\N	2	4	2022-11-05 14:20:25	2022-11-05 14:20:29	1667629229AkAX.mp3	\N		1	2022-11-05 06:30:02	2022-11-05 06:30:02	35
467	\N	\N	2	5	2022-11-05 14:20:31	2022-11-05 14:20:36	1667629236MQ8m.mp3	\N		1	2022-11-05 06:30:02	2022-11-05 06:30:02	35
468	\N	\N	2	2	2022-11-05 14:20:40	2022-11-05 14:20:42	1667629243ACpB.mp3	\N		1	2022-11-05 06:30:02	2022-11-05 06:30:02	35
469	\N	\N	2	8	2022-11-05 14:20:44	2022-11-05 14:20:52	1667629253b8si.mp3	\N		1	2022-11-05 06:30:02	2022-11-05 06:30:02	35
470	\N	\N	2	4	2022-11-05 14:20:52	2022-11-05 14:20:56	1667629257rk05.mp3	\N		1	2022-11-05 06:30:02	2022-11-05 06:30:02	35
471	\N	\N	2	8	2022-11-05 14:21:00	2022-11-05 14:21:08	1667629269ctzT.mp3	\N		1	2022-11-05 06:30:02	2022-11-05 06:30:02	35
472	\N	\N	2	2	2022-11-05 14:21:10	2022-11-05 14:21:12	1667629273F7fc.mp3	\N		1	2022-11-05 06:30:02	2022-11-05 06:30:02	35
473	\N	\N	2	1	2022-11-05 14:21:13	2022-11-05 14:21:14	1667629275mZUE.mp3	\N		1	2022-11-05 06:30:02	2022-11-05 06:30:02	35
474	\N	\N	2	2	2022-11-05 14:21:15	2022-11-05 14:21:17	16676292781HEi.mp3	\N		1	2022-11-05 06:30:02	2022-11-05 06:30:02	35
475	\N	\N	2	3	2022-11-05 14:21:17	2022-11-05 14:21:20	1667629281zJOP.mp3	\N		1	2022-11-05 06:30:02	2022-11-05 06:30:02	35
476	\N	\N	2	2	2022-11-05 14:21:23	2022-11-05 14:21:25	1667629285C47K.mp3	\N		1	2022-11-05 06:30:02	2022-11-05 06:30:02	35
477	\N	\N	2	3	2022-11-05 14:21:28	2022-11-05 14:21:31	1667629291eXMa.mp3	\N		1	2022-11-05 06:30:02	2022-11-05 06:30:02	35
478	\N	\N	2	\N	2022-11-05 14:21:31	2022-11-05 14:21:31	16676292929q5N.mp3	\N		1	2022-11-05 06:30:02	2022-11-05 06:30:02	35
479	\N	\N	2	3	2022-11-05 14:22:08	2022-11-05 14:22:11	1667629332F5JJ.mp3	\N		1	2022-11-05 06:30:02	2022-11-05 06:30:02	35
480	\N	\N	2	2	2022-11-05 14:22:14	2022-11-05 14:22:16	1667629336Okvm.mp3	\N		1	2022-11-05 06:30:02	2022-11-05 06:30:02	35
481	\N	\N	2	\N	2022-11-05 14:26:35	2022-11-05 14:26:35	1667629596XDn3.mp3	\N		1	2022-11-05 06:30:02	2022-11-05 06:30:02	35
482	\N	\N	2	18	2022-11-05 14:27:46	2022-11-05 14:28:04	1667629684ZGnn.mp3	\N		1	2022-11-05 06:30:02	2022-11-05 06:30:02	35
483	\N	\N	2	4	2022-11-05 14:28:13	2022-11-05 14:28:17	1667629698lOsE.mp3	\N		1	2022-11-05 06:30:02	2022-11-05 06:30:02	35
484	\N	\N	2	12	2022-11-05 14:28:21	2022-11-05 14:28:33	1667629714Kolh.mp3	\N		1	2022-11-05 06:30:02	2022-11-05 06:30:02	35
485	\N	\N	2	2	2022-11-05 14:28:40	2022-11-05 14:28:42	1667629722VjMr.mp3	\N		1	2022-11-05 06:30:02	2022-11-05 06:30:02	35
486	\N	\N	2	\N	2022-11-05 14:29:22	2022-11-05 14:29:22	16676297620iRr.mp3	\N		1	2022-11-05 06:30:02	2022-11-05 06:30:02	35
487	\N	\N	2	\N	2022-11-05 14:29:23	2022-11-05 14:29:23	1667629764a8Cg.mp3	\N		1	2022-11-05 06:30:02	2022-11-05 06:30:02	35
488	\N	\N	2	1	2022-11-05 14:29:25	2022-11-05 14:29:26	1667629767tM9L.mp3	\N		1	2022-11-05 06:30:02	2022-11-05 06:30:02	35
489	\N	\N	2	1	2022-11-05 14:29:28	2022-11-05 14:29:29	1667629769PcAZ.mp3	\N		1	2022-11-05 06:30:02	2022-11-05 06:30:02	35
490	\N	\N	2	\N	2022-11-05 14:29:32	2022-11-05 14:29:32	1667629773hwkR.mp3	\N		1	2022-11-05 06:30:02	2022-11-05 06:30:02	35
491	\N	\N	2	\N	2022-11-05 14:31:29	2022-11-05 14:31:29	1667629890S2gr.mp3	\N		1	2022-11-05 06:40:01	2022-11-05 06:40:01	35
492	\N	\N	2	\N	2022-11-05 14:31:31	2022-11-05 14:31:31	1667629891U8ix.mp3	\N		1	2022-11-05 06:40:01	2022-11-05 06:40:01	35
493	\N	\N	2	\N	2022-11-05 14:31:32	2022-11-05 14:31:32	1667629893FTab.mp3	\N		1	2022-11-05 06:40:01	2022-11-05 06:40:01	35
494	\N	\N	2	1	2022-11-05 14:31:34	2022-11-05 14:31:35	1667629896u7sz.mp3	\N		1	2022-11-05 06:40:01	2022-11-05 06:40:01	35
495	\N	\N	2	\N	2022-11-05 14:31:37	2022-11-05 14:31:37	16676298973yxx.mp3	\N		1	2022-11-05 06:40:01	2022-11-05 06:40:01	35
496	\N	\N	2	\N	2022-11-05 14:31:55	2022-11-05 14:31:55	16676299174vCJ.mp3	\N		1	2022-11-05 06:40:01	2022-11-05 06:40:01	35
497	\N	\N	2	1	2022-11-05 14:31:57	2022-11-05 14:31:58	1667629919nGky.mp3	\N		1	2022-11-05 06:40:01	2022-11-05 06:40:01	35
498	\N	\N	2	3	2022-11-05 14:52:09	2022-11-05 14:52:12	16676311334oAo.mp3	\N		1	2022-11-05 07:00:01	2022-11-05 07:00:01	35
499	\N	\N	2	2	2022-11-05 14:52:16	2022-11-05 14:52:18	16676311380Cw3.mp3	\N		1	2022-11-05 07:00:01	2022-11-05 07:00:01	35
500	\N	\N	2	1	2022-11-05 14:53:00	2022-11-05 14:53:01	1667631182GizO.mp3	\N		1	2022-11-05 07:00:01	2022-11-05 07:00:01	35
501	\N	\N	2	\N	2022-11-05 14:53:10	2022-11-05 14:53:10	1667631190tJs7.mp3	\N		1	2022-11-05 07:00:01	2022-11-05 07:00:01	35
502	\N	\N	2	1	2022-11-05 14:53:32	2022-11-05 14:53:33	1667631213w6bN.mp3	\N		1	2022-11-05 07:00:01	2022-11-05 07:00:01	35
503	\N	\N	2	2	2022-11-05 14:53:34	2022-11-05 14:53:36	16676312165WBB.mp3	\N		1	2022-11-05 07:00:01	2022-11-05 07:00:01	35
504	\N	\N	2	5	2022-11-05 14:53:43	2022-11-05 14:53:48	1667631228M9Gk.mp3	\N		1	2022-11-05 07:00:01	2022-11-05 07:00:01	35
505	\N	\N	2	\N	2022-11-05 14:54:04	2022-11-05 14:54:04	1667631244lfce.mp3	\N		1	2022-11-05 07:00:01	2022-11-05 07:00:01	35
506	\N	\N	2	\N	2022-11-05 14:54:22	2022-11-05 14:54:22	1667631262XzBF.mp3	\N		1	2022-11-05 07:00:01	2022-11-05 07:00:01	35
507	\N	\N	2	\N	2022-11-05 14:54:31	2022-11-05 14:54:31	1667631271SpDI.mp3	\N		1	2022-11-05 07:00:01	2022-11-05 07:00:01	35
508	\N	\N	2	1	2022-11-07 14:45:13	2022-11-07 14:45:14	1667803514VOd5.mp3	\N		1	2022-11-07 06:50:01	2022-11-07 06:50:01	35
509	\N	\N	2	1	2022-11-07 14:45:15	2022-11-07 14:45:16	1667803517PSTh.mp3	\N		1	2022-11-07 06:50:01	2022-11-07 06:50:01	35
510	\N	\N	2	1	2022-11-07 14:45:25	2022-11-07 14:45:26	1667803526K7vP.mp3	\N		1	2022-11-07 06:50:01	2022-11-07 06:50:01	35
511	\N	\N	2	\N	2022-11-08 14:57:38	2022-11-08 14:57:38	1667890660Pr6h.mp3	\N		1	2022-11-08 07:00:02	2022-11-08 07:00:02	35
512	\N	\N	2	1	2022-11-08 14:57:39	2022-11-08 14:57:40	1667890661wb93.mp3	\N		1	2022-11-08 07:00:02	2022-11-08 07:00:02	35
513	\N	\N	2	1	2022-11-08 15:02:50	2022-11-08 15:02:51	166789097204u1.mp3	\N		1	2022-11-08 07:10:02	2022-11-08 07:10:02	35
514	\N	\N	2	1	2022-11-08 15:05:09	2022-11-08 15:05:10	166789111171rs.mp3	\N		1	2022-11-08 07:10:02	2022-11-08 07:10:02	35
515	\N	\N	2	3	2022-11-08 15:05:33	2022-11-08 15:05:36	1667891137WF2v.mp3	\N		1	2022-11-08 07:10:02	2022-11-08 07:10:02	35
516	\N	\N	2	2	2022-11-08 15:05:52	2022-11-08 15:05:54	1667891155kUKw.mp3	\N		1	2022-11-08 07:10:02	2022-11-08 07:10:02	35
517	\N	\N	2	1	2022-11-08 15:05:59	2022-11-08 15:06:00	1667891161BDWj.mp3	\N		1	2022-11-08 07:10:02	2022-11-08 07:10:02	35
518	\N	\N	2	2	2022-11-08 15:06:15	2022-11-08 15:06:17	1667891178xwDs.mp3	\N		1	2022-11-08 07:10:02	2022-11-08 07:10:02	35
519	\N	\N	2	6	2022-11-08 15:06:29	2022-11-08 15:06:35	16678911956368.mp3	\N		1	2022-11-08 07:10:02	2022-11-08 07:10:02	35
520	\N	\N	2	2	2022-11-08 15:07:05	2022-11-08 15:07:07	1667891228kKo0.mp3	\N		1	2022-11-08 07:10:02	2022-11-08 07:10:02	35
521	\N	\N	2	2	2022-11-08 15:12:32	2022-11-08 15:12:34	16678915543XAq.mp3	\N		1	2022-11-08 07:20:02	2022-11-08 07:20:02	35
522	\N	\N	2	2	2022-11-08 15:13:17	2022-11-08 15:13:19	16678916007093.mp3	\N		1	2022-11-08 07:20:02	2022-11-08 07:20:02	35
523	\N	\N	2	1	2022-11-08 15:27:47	2022-11-08 15:27:48	1667892468IW3M.mp3	\N		1	2022-11-08 07:30:02	2022-11-08 07:30:02	35
524	\N	\N	2	5	2022-11-08 15:27:48	2022-11-08 15:27:53	1667892474gDVg.mp3	\N		1	2022-11-08 07:30:02	2022-11-08 07:30:02	35
525	\N	\N	2	2	2022-11-08 15:28:01	2022-11-08 15:28:03	1667892483UC1V.mp3	\N		1	2022-11-08 07:30:02	2022-11-08 07:30:02	35
526	\N	\N	2	4	2022-11-08 16:04:56	2022-11-08 16:05:00	1667894701D66u.mp3	\N		1	2022-11-08 08:10:02	2022-11-08 08:10:02	35
527	\N	\N	2	2	2022-11-08 16:05:03	2022-11-08 16:05:05	1667894706UpNf.mp3	\N		1	2022-11-08 08:10:02	2022-11-08 08:10:02	35
528	\N	\N	2	2	2022-11-08 16:05:25	2022-11-08 16:05:27	1667894728H4Gk.mp3	\N		1	2022-11-08 08:10:02	2022-11-08 08:10:02	35
529	\N	\N	2	3	2022-11-08 16:05:37	2022-11-08 16:05:40	1667894741BjjY.mp3	\N		1	2022-11-08 08:10:02	2022-11-08 08:10:02	35
530	\N	\N	2	2	2022-11-08 16:05:46	2022-11-08 16:05:48	1667894749cRz4.mp3	\N		1	2022-11-08 08:10:02	2022-11-08 08:10:02	35
531	\N	\N	2	4	2022-11-08 16:05:56	2022-11-08 16:06:00	1667894760Fh1L.mp3	\N		1	2022-11-08 08:10:02	2022-11-08 08:10:02	35
532	\N	\N	2	7	2022-11-08 16:06:04	2022-11-08 16:06:11	1667894771axWm.mp3	\N		1	2022-11-08 08:10:02	2022-11-08 08:10:02	35
533	\N	\N	2	1	2022-11-08 16:06:14	2022-11-08 16:06:15	16678947756nDJ.mp3	\N		1	2022-11-08 08:10:02	2022-11-08 08:10:02	35
534	\N	\N	2	5	2022-11-08 16:06:16	2022-11-08 16:06:21	1667894781kH27.mp3	\N		1	2022-11-08 08:10:02	2022-11-08 08:10:02	35
535	\N	\N	2	5	2022-11-08 16:06:25	2022-11-08 16:06:30	1667894790kR1k.mp3	\N		1	2022-11-08 08:10:02	2022-11-08 08:10:02	35
536	\N	\N	2	1	2022-11-08 16:06:34	2022-11-08 16:06:35	1667894795kf9Z.mp3	\N		1	2022-11-08 08:10:02	2022-11-08 08:10:02	35
537	\N	\N	2	2	2022-11-08 16:06:36	2022-11-08 16:06:38	16678947984qxf.mp3	\N		1	2022-11-08 08:10:02	2022-11-08 08:10:02	35
538	\N	\N	2	4	2022-11-08 16:06:39	2022-11-08 16:06:43	1667894803LNJt.mp3	\N		1	2022-11-08 08:10:02	2022-11-08 08:10:02	35
539	\N	\N	2	7	2022-11-08 16:06:51	2022-11-08 16:06:58	1667894818YU1b.mp3	\N		1	2022-11-08 08:10:02	2022-11-08 08:10:02	35
540	\N	\N	2	8	2022-11-08 16:07:05	2022-11-08 16:07:13	1667894834UmrC.mp3	\N		1	2022-11-08 08:10:02	2022-11-08 08:10:02	35
541	\N	\N	2	4	2022-11-08 16:07:28	2022-11-08 16:07:32	16678948520DZK.mp3	\N		1	2022-11-08 08:10:02	2022-11-08 08:10:02	35
542	\N	\N	2	10	2022-11-08 16:07:41	2022-11-08 16:07:51	166789487290sz.mp3	\N		1	2022-11-08 08:10:02	2022-11-08 08:10:02	35
543	\N	\N	2	9	2022-11-08 16:07:55	2022-11-08 16:08:04	1667894885fvAm.mp3	\N		1	2022-11-08 08:10:02	2022-11-08 08:10:02	35
544	\N	\N	2	3	2022-11-08 16:08:08	2022-11-08 16:08:11	1667894892G2Dt.mp3	\N		1	2022-11-08 08:10:02	2022-11-08 08:10:02	35
545	\N	\N	2	2	2022-11-08 16:10:23	2022-11-08 16:10:25	1667895025NaRt.mp3	\N		1	2022-11-08 08:20:01	2022-11-08 08:20:01	35
546	\N	\N	2	3	2022-11-08 16:11:15	2022-11-08 16:11:18	1667895078xUXZ.mp3	\N		1	2022-11-08 08:20:01	2022-11-08 08:20:01	35
547	\N	\N	2	1	2022-11-08 16:11:55	2022-11-08 16:11:56	16678951173iui.mp3	\N		1	2022-11-08 08:20:01	2022-11-08 08:20:01	35
548	\N	\N	2	\N	2022-11-08 16:11:59	2022-11-08 16:11:59	1667895119z6ZL.mp3	\N		1	2022-11-08 08:20:01	2022-11-08 08:20:01	35
549	\N	\N	2	\N	2022-11-08 16:12:03	2022-11-08 16:12:03	1667895123bKxA.mp3	\N		1	2022-11-08 08:20:01	2022-11-08 08:20:01	35
550	\N	\N	2	2	2022-11-08 16:12:11	2022-11-08 16:12:13	1667895133yw1v.mp3	\N		1	2022-11-08 08:20:01	2022-11-08 08:20:01	35
551	\N	\N	2	1	2022-11-08 16:12:16	2022-11-08 16:12:17	1667895138AdIA.mp3	\N		1	2022-11-08 08:20:01	2022-11-08 08:20:01	35
552	\N	\N	2	\N	2022-11-08 16:12:59	2022-11-08 16:12:59	1667895179eFa8.mp3	\N		1	2022-11-08 08:20:01	2022-11-08 08:20:01	35
553	\N	\N	2	1	2022-11-08 16:13:00	2022-11-08 16:13:01	1667895182wGqa.mp3	\N		1	2022-11-08 08:20:01	2022-11-08 08:20:01	35
554	\N	\N	2	1	2022-11-08 16:13:09	2022-11-08 16:13:10	1667895191dz5g.mp3	\N		1	2022-11-08 08:20:01	2022-11-08 08:20:01	35
555	\N	\N	2	2	2022-11-08 16:13:30	2022-11-08 16:13:32	1667895213EDdm.mp3	\N		1	2022-11-08 08:20:01	2022-11-08 08:20:01	35
556	\N	\N	2	2	2022-11-08 16:14:14	2022-11-08 16:14:16	1667895256M5mj.mp3	\N		1	2022-11-08 08:20:01	2022-11-08 08:20:01	35
557	\N	\N	2	2	2022-11-08 16:14:20	2022-11-08 16:14:22	1667895262xtqu.mp3	\N		1	2022-11-08 08:20:01	2022-11-08 08:20:01	35
558	\N	\N	2	5	2022-11-08 16:14:25	2022-11-08 16:14:30	16678952709uP4.mp3	\N		1	2022-11-08 08:20:01	2022-11-08 08:20:01	35
559	\N	\N	2	10	2022-11-08 16:14:35	2022-11-08 16:14:45	1667895285bwSt.mp3	\N		1	2022-11-08 08:20:01	2022-11-08 08:20:01	35
560	\N	\N	2	1	2022-11-08 16:14:51	2022-11-08 16:14:52	1667895293Q88Y.mp3	\N		1	2022-11-08 08:20:01	2022-11-08 08:20:01	35
561	\N	\N	2	2	2022-11-08 16:15:11	2022-11-08 16:15:13	16678953145Teh.mp3	\N		1	2022-11-08 08:20:01	2022-11-08 08:20:01	35
562	\N	\N	2	\N	2022-11-08 16:15:23	2022-11-08 16:15:23	1667895324Sif6.mp3	\N		1	2022-11-08 08:20:01	2022-11-08 08:20:01	35
563	\N	\N	2	1	2022-11-08 16:15:22	2022-11-08 16:15:23	16678953244xBB.mp3	\N		1	2022-11-08 08:20:01	2022-11-08 08:20:01	35
564	\N	\N	2	\N	2022-11-08 16:15:45	2022-11-08 16:15:45	16678953461sKH.mp3	\N		1	2022-11-08 08:20:01	2022-11-08 08:20:01	35
565	\N	\N	2	2	2022-11-08 16:15:43	2022-11-08 16:15:45	16678953468JCy.mp3	\N		1	2022-11-08 08:20:01	2022-11-08 08:20:01	35
566	\N	\N	2	2	2022-11-08 16:16:08	2022-11-08 16:16:10	1667895371rNBa.mp3	\N		1	2022-11-08 08:20:01	2022-11-08 08:20:01	35
567	\N	\N	2	2	2022-11-08 16:16:32	2022-11-08 16:16:34	1667895394M345.mp3	\N		1	2022-11-08 08:20:01	2022-11-08 08:20:01	35
568	\N	\N	2	2	2022-11-08 16:17:29	2022-11-08 16:17:31	16678954526uYh.mp3	\N		1	2022-11-08 08:20:01	2022-11-08 08:20:01	35
569	\N	\N	2	13	2022-11-08 16:17:41	2022-11-08 16:17:54	1667895475tsCF.mp3	\N		1	2022-11-08 08:20:01	2022-11-08 08:20:01	35
570	\N	\N	2	3	2022-11-08 16:17:59	2022-11-08 16:18:02	1667895483nxbn.mp3	\N		1	2022-11-08 08:20:01	2022-11-08 08:20:01	35
571	\N	\N	2	5	2022-11-08 16:18:13	2022-11-08 16:18:18	166789549867CB.mp3	\N		1	2022-11-08 08:20:01	2022-11-08 08:20:01	35
572	\N	\N	2	3	2022-11-08 16:19:11	2022-11-08 16:19:14	1667895555jcxv.mp3	\N		1	2022-11-08 08:20:01	2022-11-08 08:20:01	35
573	\N	\N	2	7	2022-11-08 16:19:28	2022-11-08 16:19:35	1667895575AxTK.mp3	\N		1	2022-11-08 08:20:01	2022-11-08 08:20:01	35
574	\N	\N	2	2	2022-11-08 16:19:42	2022-11-08 16:19:44	1667895584JVmA.mp3	\N		1	2022-11-08 08:20:01	2022-11-08 08:20:01	35
575	\N	\N	2	3	2022-11-08 16:20:18	2022-11-08 16:20:21	1667895621QLTu.mp3	\N		1	2022-11-08 08:30:01	2022-11-08 08:30:01	35
576	\N	\N	2	2	2022-11-08 16:21:11	2022-11-08 16:21:13	1667895674RhaX.mp3	\N		1	2022-11-08 08:30:01	2022-11-08 08:30:01	35
577	\N	\N	2	3	2022-11-08 16:23:41	2022-11-08 16:23:44	1667895825GMij.mp3	\N		1	2022-11-08 08:30:01	2022-11-08 08:30:01	35
578	\N	\N	2	3	2022-11-08 16:23:53	2022-11-08 16:23:56	1667895837XSD6.mp3	\N		1	2022-11-08 08:30:01	2022-11-08 08:30:01	35
579	\N	\N	2	3	2022-11-08 16:25:42	2022-11-08 16:25:45	1667895946qaAp.mp3	\N		1	2022-11-08 08:30:01	2022-11-08 08:30:01	35
580	\N	\N	2	2	2022-11-08 16:25:49	2022-11-08 16:25:51	1667895951eg9I.mp3	\N		1	2022-11-08 08:30:01	2022-11-08 08:30:01	35
581	\N	\N	2	6	2022-11-08 16:41:03	2022-11-08 16:41:09	1667896869TT9W.mp3	\N		1	2022-11-08 08:50:01	2022-11-08 08:50:01	35
582	\N	\N	2	5	2022-11-08 16:57:53	2022-11-08 16:57:58	16678978799GZb.mp3	\N		1	2022-11-08 09:00:01	2022-11-08 09:00:01	35
583	\N	\N	2	4	2022-11-08 17:17:08	2022-11-08 17:17:12	1667899032TXLl.mp3	\N		1	2022-11-08 09:20:02	2022-11-08 09:20:02	35
584	\N	\N	2	2	2022-11-08 17:31:42	2022-11-08 17:31:44	1667899904Rd5R.mp3	\N		1	2022-11-08 09:40:02	2022-11-08 09:40:02	35
585	\N	\N	2	2	2022-11-10 11:44:52	2022-11-10 11:44:54	1668051895YgBY.mp3	\N		1	2022-11-10 03:50:02	2022-11-10 03:50:02	35
586	\N	\N	2	1	2022-11-10 11:45:30	2022-11-10 11:45:31	1668051931kGD1.mp3	\N		1	2022-11-10 03:50:02	2022-11-10 03:50:02	35
587	\N	\N	2	3	2022-11-10 11:48:40	2022-11-10 11:48:43	1668052123GXfJ.mp3	\N		1	2022-11-10 03:50:02	2022-11-10 03:50:02	35
588	\N	\N	2	2	2022-11-10 11:49:06	2022-11-10 11:49:08	1668052148uri8.mp3	\N		1	2022-11-10 03:50:02	2022-11-10 03:50:02	35
589	\N	\N	2	2	2022-11-10 11:50:10	2022-11-10 11:50:12	1668052212hBoW.mp3	\N		1	2022-11-10 04:00:01	2022-11-10 04:00:01	35
590	\N	\N	2	2	2022-11-10 11:50:28	2022-11-10 11:50:30	1668052230pHnR.mp3	\N		1	2022-11-10 04:00:01	2022-11-10 04:00:01	35
591	\N	\N	2	156969	2022-11-08 16:15:35	2022-11-10 11:51:44	1668052305z8uE.mp3	\N		1	2022-11-10 04:00:01	2022-11-10 04:00:01	35
592	\N	\N	2	3	2022-11-10 11:54:09	2022-11-10 11:54:12	1668052452RWrt.mp3	\N		1	2022-11-10 04:00:01	2022-11-10 04:00:01	35
593	\N	\N	2	9	2022-11-10 11:57:02	2022-11-10 11:57:11	166805263162NE.mp3	\N		1	2022-11-10 04:00:01	2022-11-10 04:00:01	35
594	\N	\N	2	2	2022-11-10 11:57:13	2022-11-10 11:57:15	1668052635i7OL.mp3	\N		1	2022-11-10 04:00:01	2022-11-10 04:00:01	35
595	\N	\N	2	2	2022-11-10 12:00:22	2022-11-10 12:00:24	1668052824mLWF.mp3	\N		1	2022-11-10 04:10:01	2022-11-10 04:10:01	35
596	\N	\N	2	1	2022-11-10 12:01:08	2022-11-10 12:01:09	1668052869GC7M.mp3	\N		1	2022-11-10 04:10:01	2022-11-10 04:10:01	35
597	\N	\N	2	1	2022-11-10 12:01:18	2022-11-10 12:01:19	1668052879cO2E.mp3	\N		1	2022-11-10 04:10:01	2022-11-10 04:10:01	35
598	\N	\N	2	3	2022-11-10 12:01:30	2022-11-10 12:01:33	1668052893hCdG.mp3	\N		1	2022-11-10 04:10:01	2022-11-10 04:10:01	35
599	\N	\N	2	2	2022-11-10 12:02:09	2022-11-10 12:02:11	1668052932wXlc.mp3	\N		1	2022-11-10 04:10:01	2022-11-10 04:10:01	35
600	\N	\N	2	3	2022-11-10 12:02:35	2022-11-10 12:02:38	1668052958M0da.mp3	\N		1	2022-11-10 04:10:01	2022-11-10 04:10:01	35
601	\N	\N	2	2	2022-11-10 12:02:51	2022-11-10 12:02:53	1668052973XAZ9.mp3	\N		1	2022-11-10 04:10:01	2022-11-10 04:10:01	35
602	\N	\N	2	2	2022-11-10 12:04:31	2022-11-10 12:04:33	1668053073jXRF.mp3	\N		1	2022-11-10 04:10:01	2022-11-10 04:10:01	35
603	\N	\N	2	\N	2022-11-10 13:53:40	2022-11-10 13:53:40	1668059621T3mE.mp3	\N		1	2022-11-10 06:00:02	2022-11-10 06:00:02	35
604	\N	\N	2	2	2022-11-10 13:59:52	2022-11-10 13:59:54	1668059994fKiW.mp3	\N		1	2022-11-10 06:00:02	2022-11-10 06:00:02	35
605	\N	\N	2	1	2022-11-10 14:00:47	2022-11-10 14:00:48	1668060049hCR7.mp3	\N		1	2022-11-10 06:10:02	2022-11-10 06:10:02	35
606	\N	\N	2	2	2022-11-10 15:48:01	2022-11-10 15:48:03	16680664831ZOG.mp3	\N		1	2022-11-10 07:50:01	2022-11-10 07:50:01	35
607	\N	\N	2	2	2022-11-10 15:48:15	2022-11-10 15:48:17	1668066497tj4F.mp3	\N		1	2022-11-10 07:50:01	2022-11-10 07:50:01	35
608	\N	\N	2	5	2022-11-10 15:48:23	2022-11-10 15:48:28	1668066508TM9l.mp3	\N		1	2022-11-10 07:50:01	2022-11-10 07:50:01	35
609	\N	\N	2	2	2022-11-10 15:48:35	2022-11-10 15:48:37	1668066518u3Nd.mp3	\N		1	2022-11-10 07:50:01	2022-11-10 07:50:01	35
610	\N	\N	2	7	2022-11-10 15:49:07	2022-11-10 15:49:14	1668066555wKDZ.mp3	\N		1	2022-11-10 07:50:01	2022-11-10 07:50:01	35
611	\N	\N	2	3	2022-11-10 15:49:22	2022-11-10 15:49:25	1668066566Gx2Y.mp3	\N		1	2022-11-10 07:50:01	2022-11-10 07:50:01	35
612	\N	\N	2	4	2022-11-10 15:57:01	2022-11-10 15:57:05	166806702634bh.mp3	\N		1	2022-11-10 08:00:02	2022-11-10 08:00:02	35
613	\N	\N	2	3	2022-11-10 15:57:13	2022-11-10 15:57:16	1668067036xHgp.mp3	\N		1	2022-11-10 08:00:02	2022-11-10 08:00:02	35
614	\N	\N	2	2	2022-11-10 15:57:38	2022-11-10 15:57:40	1668067060mXXh.mp3	\N		1	2022-11-10 08:00:02	2022-11-10 08:00:02	35
615	\N	\N	2	4	2022-11-10 15:57:48	2022-11-10 15:57:52	1668067072q18l.mp3	\N		1	2022-11-10 08:00:02	2022-11-10 08:00:02	35
616	\N	\N	2	1	2022-11-10 16:00:09	2022-11-10 16:00:10	1668067211zTyM.mp3	\N		1	2022-11-10 08:10:01	2022-11-10 08:10:01	35
617	\N	\N	2	2	2022-11-10 16:00:20	2022-11-10 16:00:22	1668067222sCJY.mp3	\N		1	2022-11-10 08:10:01	2022-11-10 08:10:01	35
618	\N	\N	2	\N	2022-11-10 16:48:25	2022-11-10 16:48:25	1668070105dQzF.mp3	\N		1	2022-11-10 08:50:01	2022-11-10 08:50:01	35
619	\N	\N	2	1	2022-11-10 16:49:25	2022-11-10 16:49:26	1668070166Jvjt.mp3	\N		1	2022-11-10 08:50:01	2022-11-10 08:50:01	35
620	\N	\N	2	1	2022-11-10 16:49:28	2022-11-10 16:49:29	1668070169EJJi.mp3	\N		1	2022-11-10 08:50:01	2022-11-10 08:50:01	35
621	\N	\N	2	1	2022-11-10 16:50:37	2022-11-10 16:50:38	1668070238pJJM.mp3	\N		1	2022-11-10 09:00:02	2022-11-10 09:00:02	35
622	\N	\N	2	\N	2022-11-10 16:51:08	2022-11-10 16:51:08	1668070269tVtF.mp3	\N		1	2022-11-10 09:00:02	2022-11-10 09:00:02	35
623	\N	\N	2	\N	2022-11-10 16:51:10	2022-11-10 16:51:10	1668070270gG4Y.mp3	\N		1	2022-11-10 09:00:02	2022-11-10 09:00:02	35
624	\N	\N	2	1	2022-11-10 16:51:12	2022-11-10 16:51:13	1668070273xhwg.mp3	\N		1	2022-11-10 09:00:02	2022-11-10 09:00:02	35
625	\N	\N	2	\N	2022-11-10 16:51:33	2022-11-10 16:51:33	1668070293a0Iv.mp3	\N		1	2022-11-10 09:00:02	2022-11-10 09:00:02	35
626	\N	\N	2	\N	2022-11-10 16:51:35	2022-11-10 16:51:35	1668070296bH7P.mp3	\N		1	2022-11-10 09:00:02	2022-11-10 09:00:02	35
627	\N	\N	2	\N	2022-11-10 16:51:37	2022-11-10 16:51:37	1668070297W1W1.mp3	\N		1	2022-11-10 09:00:02	2022-11-10 09:00:02	35
628	\N	\N	2	\N	2022-11-10 16:53:17	2022-11-10 16:53:17	16680703982noC.mp3	\N		1	2022-11-10 09:00:02	2022-11-10 09:00:02	35
629	\N	\N	2	2	2022-11-10 16:53:18	2022-11-10 16:53:20	1668070401FAHx.mp3	\N		1	2022-11-10 09:00:02	2022-11-10 09:00:02	35
630	\N	\N	2	2	2022-11-10 16:53:58	2022-11-10 16:54:00	1668070441STL6.mp3	\N		1	2022-11-10 09:00:02	2022-11-10 09:00:02	35
631	\N	\N	2	3	2022-11-10 16:54:03	2022-11-10 16:54:06	1668070447SfK6.mp3	\N		1	2022-11-10 09:00:02	2022-11-10 09:00:02	35
632	\N	\N	2	1	2022-11-10 16:54:13	2022-11-10 16:54:14	1668070455DNM7.mp3	\N		1	2022-11-10 09:00:02	2022-11-10 09:00:02	35
633	\N	\N	2	2	2022-11-10 16:54:20	2022-11-10 16:54:22	16680704639aVT.mp3	\N		1	2022-11-10 09:00:02	2022-11-10 09:00:02	35
634	\N	\N	2	\N	2022-11-10 16:54:30	2022-11-10 16:54:30	1668070471nlvS.mp3	\N		1	2022-11-10 09:00:02	2022-11-10 09:00:02	35
635	\N	\N	2	\N	2022-11-10 16:54:32	2022-11-10 16:54:32	1668070473ESTU.mp3	\N		1	2022-11-10 09:00:02	2022-11-10 09:00:02	35
636	\N	\N	2	1	2022-11-10 16:54:33	2022-11-10 16:54:34	1668070475421b.mp3	\N		1	2022-11-10 09:00:02	2022-11-10 09:00:02	35
637	\N	\N	2	3	2022-11-10 16:56:53	2022-11-10 16:56:56	16680706169BRa.mp3	\N		1	2022-11-10 09:00:02	2022-11-10 09:00:02	35
638	\N	\N	2	2	2022-11-10 16:56:59	2022-11-10 16:57:01	16680706212Qkc.mp3	\N		1	2022-11-10 09:00:02	2022-11-10 09:00:02	35
639	\N	\N	2	1	2022-11-10 16:57:05	2022-11-10 16:57:06	1668070626IQ3r.mp3	\N		1	2022-11-10 09:00:02	2022-11-10 09:00:02	35
640	\N	\N	2	\N	2022-11-10 17:34:19	2022-11-10 17:34:19	16680728607PUy.mp3	\N		1	2022-11-10 09:40:01	2022-11-10 09:40:01	35
641	\N	\N	2	\N	2022-11-10 17:34:39	2022-11-10 17:34:39	1668072880n5cJ.mp3	\N		1	2022-11-10 09:40:01	2022-11-10 09:40:01	35
642	\N	\N	2	4	2022-11-10 17:34:40	2022-11-10 17:34:44	16680728845ZfY.mp3	\N		1	2022-11-10 09:40:01	2022-11-10 09:40:01	35
643	\N	\N	2	1	2022-11-11 09:04:06	2022-11-11 09:04:07	1668128648x0eo.mp3	\N		1	2022-11-11 01:10:01	2022-11-11 01:10:01	35
644	\N	\N	2	2	2022-11-11 09:04:10	2022-11-11 09:04:12	1668128652454I.mp3	\N		1	2022-11-11 01:10:01	2022-11-11 01:10:01	35
645	\N	\N	2	1	2022-11-11 09:39:41	2022-11-11 09:39:42	16681307833XYP.mp3	\N		1	2022-11-11 01:40:01	2022-11-11 01:40:01	35
646	\N	\N	2	1	2022-11-11 09:46:07	2022-11-11 09:46:08	1668131169Y2u6.mp3	\N		1	2022-11-11 01:50:01	2022-11-11 01:50:01	35
647	\N	\N	2	2	2022-11-11 09:46:50	2022-11-11 09:46:52	1668131213Km7q.mp3	\N		1	2022-11-11 01:50:01	2022-11-11 01:50:01	35
648	\N	\N	2	2	2022-11-11 09:47:15	2022-11-11 09:47:17	1668131238Z44W.mp3	\N		1	2022-11-11 01:50:01	2022-11-11 01:50:01	35
649	\N	\N	2	\N	2022-11-11 09:47:29	2022-11-11 09:47:29	1668131250hyjY.mp3	\N		1	2022-11-11 01:50:01	2022-11-11 01:50:01	35
650	\N	\N	2	5	2022-11-11 09:48:12	2022-11-11 09:48:17	1668131297Cn42.mp3	\N		1	2022-11-11 01:50:01	2022-11-11 01:50:01	35
651	\N	\N	2	2	2022-11-11 09:48:30	2022-11-11 09:48:32	16681313129dGV.mp3	\N		1	2022-11-11 01:50:01	2022-11-11 01:50:01	35
652	\N	\N	2	5	2022-11-11 09:51:06	2022-11-11 09:51:11	1668131472yN6z.mp3	\N		1	2022-11-11 02:00:01	2022-11-11 02:00:01	35
653	\N	\N	2	1	2022-11-11 09:52:13	2022-11-11 09:52:14	1668131535IuIT.mp3	\N		1	2022-11-11 02:00:01	2022-11-11 02:00:01	35
654	\N	\N	2	3	2022-11-11 09:58:30	2022-11-11 09:58:33	1668131913bHKt.mp3	\N		1	2022-11-11 02:00:01	2022-11-11 02:00:01	35
655	\N	\N	2	\N	2022-11-11 09:59:13	2022-11-11 09:59:13	1668131953D1yi.mp3	\N		1	2022-11-11 02:00:01	2022-11-11 02:00:01	35
656	\N	\N	2	\N	2022-11-11 09:59:26	2022-11-11 09:59:26	1668131966l1Sq.mp3	\N		1	2022-11-11 02:00:01	2022-11-11 02:00:01	35
657	\N	\N	2	3	2022-11-11 10:06:26	2022-11-11 10:06:29	1668132390jwtO.mp3	\N		1	2022-11-11 02:10:01	2022-11-11 02:10:01	35
658	\N	\N	2	1	2022-11-11 10:06:42	2022-11-11 10:06:43	1668132404aX9H.mp3	\N		1	2022-11-11 02:10:01	2022-11-11 02:10:01	35
659	\N	\N	2	3	2022-11-11 10:08:01	2022-11-11 10:08:04	1668132485u5uH.mp3	\N		1	2022-11-11 02:10:01	2022-11-11 02:10:01	35
660	\N	\N	2	4	2022-11-11 10:08:20	2022-11-11 10:08:24	1668132505TD8l.mp3	\N		1	2022-11-11 02:10:01	2022-11-11 02:10:01	35
661	\N	\N	2	2	2022-11-11 10:08:45	2022-11-11 10:08:47	1668132528bjdS.mp3	\N		1	2022-11-11 02:10:01	2022-11-11 02:10:01	35
662	\N	\N	2	\N	2022-11-11 10:09:01	2022-11-11 10:09:01	1668132542S228.mp3	\N		1	2022-11-11 02:10:01	2022-11-11 02:10:01	35
663	\N	\N	2	\N	2022-11-11 10:09:16	2022-11-11 10:09:16	1668132557c0mF.mp3	\N		1	2022-11-11 02:10:01	2022-11-11 02:10:01	35
664	\N	\N	2	1	2022-11-11 13:46:35	2022-11-11 13:46:36	1668145596QQNv.mp3	\N		1	2022-11-11 05:50:01	2022-11-11 05:50:01	35
665	\N	\N	2	1	2022-11-11 13:46:37	2022-11-11 13:46:38	1668145598binc.mp3	\N		1	2022-11-11 05:50:01	2022-11-11 05:50:01	35
666	\N	\N	2	1	2022-11-11 13:46:40	2022-11-11 13:46:41	16681456019baX.mp3	\N		1	2022-11-11 05:50:01	2022-11-11 05:50:01	35
667	\N	\N	2	1	2022-11-11 13:46:43	2022-11-11 13:46:44	1668145604P1gM.mp3	\N		1	2022-11-11 05:50:01	2022-11-11 05:50:01	35
668	\N	\N	2	\N	2022-11-11 13:46:47	2022-11-11 13:46:47	16681456077fKV.mp3	\N		1	2022-11-11 05:50:01	2022-11-11 05:50:01	35
669	\N	\N	2	1	2022-11-11 13:46:49	2022-11-11 13:46:50	1668145610T3JE.mp3	\N		1	2022-11-11 05:50:01	2022-11-11 05:50:01	35
670	\N	\N	2	\N	2022-11-11 13:47:02	2022-11-11 13:47:02	1668145623Jdzq.mp3	\N		1	2022-11-11 05:50:01	2022-11-11 05:50:01	35
671	\N	\N	2	\N	2022-11-11 13:47:04	2022-11-11 13:47:04	166814562471TU.mp3	\N		1	2022-11-11 05:50:01	2022-11-11 05:50:01	35
672	\N	\N	2	\N	2022-11-11 13:47:07	2022-11-11 13:47:07	1668145628IdY2.mp3	\N		1	2022-11-11 05:50:01	2022-11-11 05:50:01	35
673	\N	\N	2	\N	2022-11-11 13:47:09	2022-11-11 13:47:09	1668145629S2Ro.mp3	\N		1	2022-11-11 05:50:01	2022-11-11 05:50:01	35
674	\N	\N	2	\N	2022-11-11 13:47:10	2022-11-11 13:47:10	1668145631cFkW.mp3	\N		1	2022-11-11 05:50:01	2022-11-11 05:50:01	35
675	\N	\N	2	1	2022-11-11 13:49:22	2022-11-11 13:49:23	1668145764iRWa.mp3	\N		1	2022-11-11 05:50:01	2022-11-11 05:50:01	35
676	\N	\N	2	\N	2022-11-11 13:49:24	2022-11-11 13:49:24	1668145765QGWe.mp3	\N		1	2022-11-11 05:50:01	2022-11-11 05:50:01	35
677	\N	\N	2	\N	2022-11-11 13:51:46	2022-11-11 13:51:46	1668145907605A.mp3	\N		1	2022-11-11 06:00:02	2022-11-11 06:00:02	35
678	\N	\N	2	\N	2022-11-11 13:51:50	2022-11-11 13:51:50	1668145911WX7J.mp3	\N		1	2022-11-11 06:00:02	2022-11-11 06:00:02	35
679	\N	\N	2	1	2022-11-11 13:51:51	2022-11-11 13:51:52	1668145912fS31.mp3	\N		1	2022-11-11 06:00:02	2022-11-11 06:00:02	35
680	\N	\N	2	\N	2022-11-11 14:50:07	2022-11-11 14:50:07	1668149408PHWl.mp3	\N		1	2022-11-11 07:00:02	2022-11-11 07:00:02	35
681	\N	\N	2	1	2022-11-15 13:03:59	2022-11-15 13:04:00	1668488640UpmH.mp3	\N		1	2022-11-15 05:10:02	2022-11-15 05:10:02	35
682	\N	\N	2	5	2022-11-16 10:10:26	2022-11-16 10:10:31	16685646317Q4k.mp3	\N		1	2022-11-16 02:20:01	2022-11-16 02:20:01	35
683	\N	\N	2	6	2022-11-16 10:10:38	2022-11-16 10:10:44	1668564645MCQP.mp3	\N		1	2022-11-16 02:20:01	2022-11-16 02:20:01	35
684	\N	\N	2	\N	2022-11-16 10:11:05	2022-11-16 10:11:05	1668564665omKF.mp3	\N		1	2022-11-16 02:20:01	2022-11-16 02:20:01	35
685	\N	\N	2	5	2022-11-16 10:11:12	2022-11-16 10:11:17	1668564678AsSI.mp3	\N		1	2022-11-16 02:20:01	2022-11-16 02:20:01	35
686	\N	\N	2	1	2022-11-16 10:11:19	2022-11-16 10:11:20	166856468157a5.mp3	\N		1	2022-11-16 02:20:01	2022-11-16 02:20:01	35
687	\N	\N	2	2	2022-11-16 10:11:22	2022-11-16 10:11:24	1668564684lpk8.mp3	\N		1	2022-11-16 02:20:01	2022-11-16 02:20:01	35
688	\N	\N	2	2	2022-11-16 10:11:26	2022-11-16 10:11:28	1668564688zuCH.mp3	\N		1	2022-11-16 02:20:01	2022-11-16 02:20:01	35
689	\N	\N	2	2	2022-11-16 10:11:32	2022-11-16 10:11:34	1668564694IUZa.mp3	\N		1	2022-11-16 02:20:01	2022-11-16 02:20:01	35
690	\N	\N	2	23	2022-11-16 10:11:46	2022-11-16 10:12:09	1668564729KrW3.mp3	\N		1	2022-11-16 02:20:01	2022-11-16 02:20:01	35
691	\N	\N	2	2	2022-11-16 10:12:23	2022-11-16 10:12:25	16685647453veI.mp3	\N		1	2022-11-16 02:20:01	2022-11-16 02:20:01	35
692	\N	\N	2	6	2022-11-16 10:12:55	2022-11-16 10:13:01	1668564782vkUJ.mp3	\N		1	2022-11-16 02:20:01	2022-11-16 02:20:01	35
693	\N	\N	2	3	2022-11-16 10:13:03	2022-11-16 10:13:06	1668564787Rw2o.mp3	\N		1	2022-11-16 02:20:01	2022-11-16 02:20:01	35
694	\N	\N	2	4	2022-11-16 10:14:31	2022-11-16 10:14:35	16685648765hHZ.mp3	\N		1	2022-11-16 02:20:01	2022-11-16 02:20:01	35
695	\N	\N	2	2	2022-11-16 10:14:36	2022-11-16 10:14:38	166856487921Wx.mp3	\N		1	2022-11-16 02:20:01	2022-11-16 02:20:01	35
696	\N	\N	2	4	2022-11-16 10:15:04	2022-11-16 10:15:08	1668564908E9rf.mp3	\N		1	2022-11-16 02:20:01	2022-11-16 02:20:01	35
697	\N	\N	2	2	2022-11-16 10:15:10	2022-11-16 10:15:12	1668564913MgUU.mp3	\N		1	2022-11-16 02:20:01	2022-11-16 02:20:01	35
698	\N	\N	2	670257	2022-11-08 16:04:56	2022-11-16 10:15:53	1668564953b9NA.mp3	\N		1	2022-11-16 02:20:01	2022-11-16 02:20:01	35
699	\N	\N	2	5	2022-11-16 10:16:45	2022-11-16 10:16:50	1668565011fOnS.mp3	\N		1	2022-11-16 02:20:01	2022-11-16 02:20:01	35
700	\N	\N	2	1	2022-11-16 10:17:10	2022-11-16 10:17:11	1668565032Q4Hh.mp3	\N		1	2022-11-16 02:20:01	2022-11-16 02:20:01	35
701	\N	\N	2	1	2022-11-17 10:13:51	2022-11-17 10:13:52	1668651232pAYD.mp3	\N		1	2022-11-17 02:20:01	2022-11-17 02:20:01	35
702	\N	\N	2	\N	2022-11-18 09:17:00	2022-11-18 09:17:00	1668734221ogg3.mp3	\N		1	2022-11-18 01:20:02	2022-11-18 01:20:02	35
703	\N	\N	2	\N	2022-11-18 09:17:06	2022-11-18 09:17:06	1668734227ZZR8.mp3	\N		1	2022-11-18 01:20:02	2022-11-18 01:20:02	35
704	\N	\N	2	\N	2022-11-18 09:17:20	2022-11-18 09:17:20	1668734240M2hO.mp3	\N		1	2022-11-18 01:20:02	2022-11-18 01:20:02	35
705	\N	\N	2	1	2022-11-18 09:17:18	2022-11-18 09:17:19	1668734240AuTU.mp3	\N		1	2022-11-18 01:20:02	2022-11-18 01:20:02	35
706	\N	\N	2	\N	2022-11-18 09:17:21	2022-11-18 09:17:21	1668734241hCMI.mp3	\N		1	2022-11-18 01:20:02	2022-11-18 01:20:02	35
707	\N	\N	2	\N	2022-11-18 11:07:52	2022-11-18 11:07:52	16687408725FVw.mp3	\N		1	2022-11-18 03:10:01	2022-11-18 03:10:01	35
708	\N	\N	2	\N	2022-11-18 11:07:54	2022-11-18 11:07:54	1668740875q5ZM.mp3	\N		1	2022-11-18 03:10:01	2022-11-18 03:10:01	35
709	\N	\N	2	\N	2022-11-18 11:07:57	2022-11-18 11:07:57	1668740878tGuY.mp3	\N		1	2022-11-18 03:10:01	2022-11-18 03:10:01	35
710	\N	\N	2	1	2022-11-18 11:07:59	2022-11-18 11:08:00	16687408801MMu.mp3	\N		1	2022-11-18 03:10:01	2022-11-18 03:10:01	35
711	\N	\N	2	1	2022-11-18 11:08:01	2022-11-18 11:08:02	1668740882GjKQ.mp3	\N		1	2022-11-18 03:10:01	2022-11-18 03:10:01	35
712	\N	\N	2	2	2022-11-18 11:08:03	2022-11-18 11:08:05	1668740886Lat5.mp3	\N		1	2022-11-18 03:10:01	2022-11-18 03:10:01	35
713	\N	\N	2	1	2022-11-18 11:08:11	2022-11-18 11:08:12	1668740892J0Z1.mp3	\N		1	2022-11-18 03:10:01	2022-11-18 03:10:01	35
714	\N	\N	2	\N	2022-11-18 11:08:19	2022-11-18 11:08:19	16687409000X8D.mp3	\N		1	2022-11-18 03:10:01	2022-11-18 03:10:01	35
715	\N	\N	2	1	2022-11-18 11:08:20	2022-11-18 11:08:21	1668740902vU26.mp3	\N		1	2022-11-18 03:10:01	2022-11-18 03:10:01	35
716	\N	\N	2	2	2022-11-18 11:08:49	2022-11-18 11:08:51	1668740932iLnf.mp3	\N		1	2022-11-18 03:10:01	2022-11-18 03:10:01	35
717	\N	\N	2	3	2022-11-18 11:08:55	2022-11-18 11:08:58	1668740939tI2F.mp3	\N		1	2022-11-18 03:10:01	2022-11-18 03:10:01	35
718	\N	\N	2	2	2022-11-18 11:09:00	2022-11-18 11:09:02	1668740942qmM2.mp3	\N		1	2022-11-18 03:10:01	2022-11-18 03:10:01	35
719	\N	\N	2	\N	2022-11-18 11:10:04	2022-11-18 11:10:04	1668741005gfck.mp3	\N		1	2022-11-18 03:20:02	2022-11-18 03:20:02	35
720	\N	\N	2	\N	2022-11-18 11:10:05	2022-11-18 11:10:05	1668741006PcCz.mp3	\N		1	2022-11-18 03:20:02	2022-11-18 03:20:02	35
721	\N	\N	2	1	2022-11-18 11:10:23	2022-11-18 11:10:24	1668741025lW63.mp3	\N		1	2022-11-18 03:20:02	2022-11-18 03:20:02	35
722	\N	\N	2	\N	2022-11-18 11:10:26	2022-11-18 11:10:26	1668741026BrxL.mp3	\N		1	2022-11-18 03:20:02	2022-11-18 03:20:02	35
723	\N	\N	2	\N	2022-11-18 11:11:00	2022-11-18 11:11:00	1668741061yF8a.mp3	\N		1	2022-11-18 03:20:02	2022-11-18 03:20:02	35
724	\N	\N	2	\N	2022-11-18 11:11:12	2022-11-18 11:11:12	1668741073742X.mp3	\N		1	2022-11-18 03:20:02	2022-11-18 03:20:02	35
725	\N	\N	2	\N	2022-11-18 13:00:41	2022-11-18 13:00:41	1668747642ZFv2.mp3	\N		1	2022-11-18 05:10:01	2022-11-18 05:10:01	35
726	\N	\N	2	\N	2022-11-18 13:00:42	2022-11-18 13:00:42	1668747643vQDm.mp3	\N		1	2022-11-18 05:10:01	2022-11-18 05:10:01	35
727	\N	\N	2	\N	2022-11-18 13:00:43	2022-11-18 13:00:43	1668747644etkn.mp3	\N		1	2022-11-18 05:10:01	2022-11-18 05:10:01	35
728	\N	\N	2	1	2022-11-21 13:41:38	2022-11-21 13:41:39	1669009299kiW3.mp3	\N		1	2022-11-21 05:50:01	2022-11-21 05:50:01	35
729	\N	\N	2	1	2022-11-21 13:41:40	2022-11-21 13:41:41	1669009301taY0.mp3	\N		1	2022-11-21 05:50:01	2022-11-21 05:50:01	35
730	\N	\N	2	1	2022-11-21 13:41:42	2022-11-21 13:41:43	1669009303NP6L.mp3	\N		1	2022-11-21 05:50:01	2022-11-21 05:50:01	35
731	\N	\N	2	1	2022-11-21 13:41:52	2022-11-21 13:41:53	1669009314iev2.mp3	\N		1	2022-11-21 05:50:01	2022-11-21 05:50:01	35
732	\N	\N	2	\N	2022-11-21 14:07:02	2022-11-21 14:07:02	1669010822idMg.mp3	\N		1	2022-11-21 06:10:02	2022-11-21 06:10:02	35
733	\N	\N	2	\N	2022-11-21 14:39:54	2022-11-21 14:39:54	1669012795lPb0.mp3	\N		1	2022-11-21 06:40:02	2022-11-21 06:40:02	35
734	\N	\N	2	1	2022-11-21 14:46:52	2022-11-21 14:46:53	1669013214yHEq.mp3	\N		1	2022-11-21 06:50:02	2022-11-21 06:50:02	35
735	\N	\N	2	2	2022-11-21 15:08:41	2022-11-21 15:08:43	1669014523IlfQ.mp3	\N		1	2022-11-21 07:10:01	2022-11-21 07:10:01	35
736	\N	\N	2	1	2022-11-21 15:12:37	2022-11-21 15:12:38	1669014759Xa1F.mp3	\N		1	2022-11-21 07:20:02	2022-11-21 07:20:02	35
737	\N	\N	2	2	2022-11-21 15:12:49	2022-11-21 15:12:51	1669014772Bspd.mp3	\N		1	2022-11-21 07:20:02	2022-11-21 07:20:02	35
738	\N	\N	2	\N	2022-11-21 16:06:52	2022-11-21 16:06:52	1669018013Xu2M.mp3	\N		1	2022-11-21 08:10:01	2022-11-21 08:10:01	35
739	\N	\N	2	1	2022-11-21 16:06:54	2022-11-21 16:06:55	1669018015yBMF.mp3	\N		1	2022-11-21 08:10:01	2022-11-21 08:10:01	35
740	\N	\N	2	\N	2022-11-21 16:06:57	2022-11-21 16:06:57	1669018018CYT4.mp3	\N		1	2022-11-21 08:10:01	2022-11-21 08:10:01	35
741	\N	\N	2	\N	2022-11-21 16:07:18	2022-11-21 16:07:18	1669018039DsQX.mp3	\N		1	2022-11-21 08:10:01	2022-11-21 08:10:01	35
742	\N	\N	2	1	2022-11-21 16:07:20	2022-11-21 16:07:21	1669018041DRWx.mp3	\N		1	2022-11-21 08:10:01	2022-11-21 08:10:01	35
743	\N	\N	2	\N	2022-11-21 16:08:30	2022-11-21 16:08:30	1669018111Ag7E.mp3	\N		1	2022-11-21 08:10:01	2022-11-21 08:10:01	35
744	\N	\N	2	\N	2022-11-21 16:26:30	2022-11-21 16:26:30	1669019190BCNH.mp3	\N		1	2022-11-21 08:30:02	2022-11-21 08:30:02	35
745	\N	\N	2	1	2022-11-21 16:26:30	2022-11-21 16:26:31	16690191918kac.mp3	\N		1	2022-11-21 08:30:02	2022-11-21 08:30:02	35
746	\N	\N	2	1	2022-11-21 16:26:31	2022-11-21 16:26:32	1669019193cxbJ.mp3	\N		1	2022-11-21 08:30:02	2022-11-21 08:30:02	35
747	\N	\N	2	1	2022-11-21 18:09:23	2022-11-21 18:09:24	1669025365sp7h.mp3	\N		1	2022-11-21 10:10:02	2022-11-21 10:10:02	35
748	\N	\N	2	\N	2022-11-21 18:10:11	2022-11-21 18:10:11	1669025412tPlG.mp3	\N		1	2022-11-21 10:20:01	2022-11-21 10:20:01	35
749	\N	\N	2	\N	2022-11-21 18:26:57	2022-11-21 18:26:57	1669026417oFuV.mp3	\N		1	2022-11-21 10:30:02	2022-11-21 10:30:02	35
750	\N	\N	2	1	2022-11-21 18:26:59	2022-11-21 18:27:00	1669026420wg1G.mp3	\N		1	2022-11-21 10:30:02	2022-11-21 10:30:02	35
751	\N	\N	2	\N	2022-11-22 09:57:25	2022-11-22 09:57:25	1669082245vEP1.mp3	\N		1	2022-11-22 02:00:01	2022-11-22 02:00:01	35
752	\N	\N	2	3	2022-11-22 13:22:31	2022-11-22 13:22:34	1669094555krgq.mp3	\N		1	2022-11-22 05:30:01	2022-11-22 05:30:01	35
753	\N	\N	2	3	2022-11-22 13:22:39	2022-11-22 13:22:42	1669094563CN2G.mp3	\N		1	2022-11-22 05:30:01	2022-11-22 05:30:01	35
754	\N	\N	2	\N	2022-11-22 13:22:45	2022-11-22 13:22:45	16690945660vYD.mp3	\N		1	2022-11-22 05:30:01	2022-11-22 05:30:01	35
755	\N	\N	2	3	2022-11-22 13:22:46	2022-11-22 13:22:49	1669094569G8mq.mp3	\N		1	2022-11-22 05:30:01	2022-11-22 05:30:01	35
756	\N	\N	2	2	2022-11-22 13:22:51	2022-11-22 13:22:53	1669094574tpbN.mp3	\N		1	2022-11-22 05:30:01	2022-11-22 05:30:01	35
757	\N	\N	2	3	2022-11-22 14:29:58	2022-11-22 14:30:01	1669098602LCAh.mp3	\N		1	2022-11-22 06:40:02	2022-11-22 06:40:02	35
758	\N	\N	2	5	2022-11-22 14:30:46	2022-11-22 14:30:51	1669098651jzq4.mp3	\N		1	2022-11-22 06:40:02	2022-11-22 06:40:02	35
759	\N	\N	2	2	2022-11-22 14:31:03	2022-11-22 14:31:05	1669098666wLhj.mp3	\N		1	2022-11-22 06:40:02	2022-11-22 06:40:02	35
760	\N	\N	2	1	2022-11-22 14:32:00	2022-11-22 14:32:01	1669098721tRrp.mp3	\N		1	2022-11-22 06:40:02	2022-11-22 06:40:02	35
761	\N	\N	2	2	2022-11-22 14:32:02	2022-11-22 14:32:04	1669098724jkic.mp3	\N		1	2022-11-22 06:40:02	2022-11-22 06:40:02	35
762	\N	\N	2	1	2022-11-22 14:32:06	2022-11-22 14:32:07	1669098728vtAl.mp3	\N		1	2022-11-22 06:40:02	2022-11-22 06:40:02	35
763	\N	\N	2	1	2022-11-22 14:32:07	2022-11-22 14:32:08	1669098728bahp.mp3	\N		1	2022-11-22 06:40:02	2022-11-22 06:40:02	35
764	\N	\N	2	2	2022-11-22 14:32:10	2022-11-22 14:32:12	1669098732Zjx0.mp3	\N		1	2022-11-22 06:40:02	2022-11-22 06:40:02	35
765	\N	\N	2	3	2022-11-22 14:32:39	2022-11-22 14:32:42	1669098762OYJA.mp3	\N		1	2022-11-22 06:40:02	2022-11-22 06:40:02	35
766	\N	\N	2	2	2022-11-22 14:33:01	2022-11-22 14:33:03	1669098783yIrB.mp3	\N		1	2022-11-22 06:40:02	2022-11-22 06:40:02	35
767	\N	\N	2	1	2022-11-22 14:38:12	2022-11-22 14:38:13	1669099093S2rc.mp3	\N		1	2022-11-22 06:40:02	2022-11-22 06:40:02	35
768	\N	\N	2	3	2022-11-22 14:38:13	2022-11-22 14:38:16	1669099096rVyt.mp3	\N		1	2022-11-22 06:40:02	2022-11-22 06:40:02	35
769	\N	\N	2	2	2022-11-22 14:39:35	2022-11-22 14:39:37	16690991770RS5.mp3	\N		1	2022-11-22 06:40:02	2022-11-22 06:40:02	35
770	\N	\N	2	3	2022-11-22 14:40:28	2022-11-22 14:40:31	166909923168nR.mp3	\N		1	2022-11-22 06:50:02	2022-11-22 06:50:02	35
771	\N	\N	2	1	2022-11-22 14:51:54	2022-11-22 14:51:55	1669099916rmbn.mp3	\N		1	2022-11-22 07:00:01	2022-11-22 07:00:01	35
772	\N	\N	2	2	2022-11-22 14:51:55	2022-11-22 14:51:57	1669099918dvri.mp3	\N		1	2022-11-22 07:00:01	2022-11-22 07:00:01	35
773	\N	\N	2	1	2022-11-22 14:52:00	2022-11-22 14:52:01	1669099921Bjkw.mp3	\N		1	2022-11-22 07:00:01	2022-11-22 07:00:01	35
774	\N	\N	2	1	2022-11-22 14:52:02	2022-11-22 14:52:03	1669099924ktyo.mp3	\N		1	2022-11-22 07:00:01	2022-11-22 07:00:01	35
775	\N	\N	2	1	2022-11-22 14:52:05	2022-11-22 14:52:06	1669099927ny0z.mp3	\N		1	2022-11-22 07:00:01	2022-11-22 07:00:01	35
776	\N	\N	2	1	2022-11-22 14:54:12	2022-11-22 14:54:13	1669100054rnlV.mp3	\N		1	2022-11-22 07:00:01	2022-11-22 07:00:01	35
777	\N	\N	2	\N	2022-11-22 14:55:49	2022-11-22 14:55:49	1669100149A7Ah.mp3	\N		1	2022-11-22 07:00:01	2022-11-22 07:00:01	35
778	\N	\N	2	\N	2022-11-22 14:55:52	2022-11-22 14:55:52	1669100152c7Jg.mp3	\N		1	2022-11-22 07:00:01	2022-11-22 07:00:01	35
779	\N	\N	2	\N	2022-11-22 14:55:52	2022-11-22 14:55:52	1669100153QBKa.mp3	\N		1	2022-11-22 07:00:01	2022-11-22 07:00:01	35
780	\N	\N	2	\N	2022-11-22 14:56:21	2022-11-22 14:56:21	1669100181yGjU.mp3	\N		1	2022-11-22 07:00:01	2022-11-22 07:00:01	35
781	\N	\N	2	2	2022-11-22 14:57:52	2022-11-22 14:57:54	1669100274aWkD.mp3	\N		1	2022-11-22 07:00:01	2022-11-22 07:00:01	35
782	\N	\N	2	3	2022-11-22 14:58:02	2022-11-22 14:58:05	1669100285KXYw.mp3	\N		1	2022-11-22 07:00:01	2022-11-22 07:00:01	35
783	\N	\N	2	2	2022-11-22 14:58:12	2022-11-22 14:58:14	1669100294uCyb.mp3	\N		1	2022-11-22 07:00:01	2022-11-22 07:00:01	35
784	\N	\N	2	3	2022-11-22 15:05:26	2022-11-22 15:05:29	16691007302nao.mp3	\N		1	2022-11-22 07:10:02	2022-11-22 07:10:02	35
785	\N	\N	2	4	2022-11-22 15:06:43	2022-11-22 15:06:47	1669100807uSqn.mp3	\N		1	2022-11-22 07:10:02	2022-11-22 07:10:02	35
786	\N	\N	2	5	2022-11-22 15:08:57	2022-11-22 15:09:02	16691009432zrk.mp3	\N		1	2022-11-22 07:10:02	2022-11-22 07:10:02	35
787	\N	\N	2	1	2022-11-22 15:09:06	2022-11-22 15:09:07	1669100948lWSV.mp3	\N		1	2022-11-22 07:10:02	2022-11-22 07:10:02	35
788	\N	\N	2	3	2022-11-22 15:09:08	2022-11-22 15:09:11	1669100952Y3vv.mp3	\N		1	2022-11-22 07:10:02	2022-11-22 07:10:02	35
789	\N	\N	2	\N	2022-11-22 15:17:06	2022-11-22 15:17:06	1669101427sWwU.mp3	\N		1	2022-11-22 07:20:01	2022-11-22 07:20:01	35
790	\N	\N	2	12	2022-11-22 16:09:14	2022-11-22 16:09:26	1669104567vxMh.mp3	\N		1	2022-11-22 08:10:02	2022-11-22 08:10:02	35
791	\N	\N	2	\N	2022-11-22 16:10:06	2022-11-22 16:10:06	1669104607IeDf.mp3	\N		1	2022-11-22 08:20:01	2022-11-22 08:20:01	35
792	\N	\N	2	1	2022-11-22 16:11:30	2022-11-22 16:11:31	16691046927HOw.mp3	\N		1	2022-11-22 08:20:01	2022-11-22 08:20:01	35
793	\N	\N	2	21	2022-11-22 16:11:34	2022-11-22 16:11:55	1669104716mQ6D.mp3	\N		1	2022-11-22 08:20:01	2022-11-22 08:20:01	35
794	\N	\N	2	13	2022-11-22 16:11:57	2022-11-22 16:12:10	1669104731oV7P.mp3	\N		1	2022-11-22 08:20:01	2022-11-22 08:20:01	35
795	\N	\N	2	16	2022-11-22 16:12:49	2022-11-22 16:13:05	166910478646n6.mp3	\N		1	2022-11-22 08:20:01	2022-11-22 08:20:01	35
796	\N	\N	2	14	2022-11-22 16:13:08	2022-11-22 16:13:22	1669104803Kyf9.mp3	\N		1	2022-11-22 08:20:01	2022-11-22 08:20:01	35
797	\N	\N	2	14	2022-11-22 16:13:26	2022-11-22 16:13:40	1669104821PEeJ.mp3	\N		1	2022-11-22 08:20:01	2022-11-22 08:20:01	35
798	\N	\N	2	9	2022-11-22 16:15:46	2022-11-22 16:15:55	1669104955tsaV.mp3	\N		1	2022-11-22 08:20:01	2022-11-22 08:20:01	35
799	\N	\N	2	13	2022-11-22 16:16:31	2022-11-22 16:16:44	1669105005qlZH.mp3	\N		1	2022-11-22 08:20:01	2022-11-22 08:20:01	35
800	\N	\N	2	11	2022-11-22 16:17:44	2022-11-22 16:17:55	1669105075td62.mp3	\N		1	2022-11-22 08:20:01	2022-11-22 08:20:01	35
801	\N	\N	2	12	2022-11-22 16:19:03	2022-11-22 16:19:15	166910515566qw.mp3	\N		1	2022-11-22 08:20:01	2022-11-22 08:20:01	35
802	\N	\N	2	1	2022-11-22 16:19:49	2022-11-22 16:19:50	1669105190TBCW.mp3	\N		1	2022-11-22 08:20:01	2022-11-22 08:20:01	35
803	\N	\N	2	5	2022-11-22 16:19:50	2022-11-22 16:19:55	1669105196F8GX.mp3	\N		1	2022-11-22 08:20:01	2022-11-22 08:20:01	35
804	\N	\N	2	\N	2022-11-23 09:31:50	2022-11-23 09:31:50	1669180323fsDd.mp3	\N		1	2022-11-23 05:20:02	2022-11-23 05:20:02	35
805	\N	\N	2	9	2022-11-23 09:32:05	2022-11-23 09:32:14	16691803230ubY.mp3	\N		1	2022-11-23 05:20:02	2022-11-23 05:20:02	35
806	\N	\N	2	2	2022-11-23 09:32:29	2022-11-23 09:32:31	1669180323Ao2O.mp3	\N		1	2022-11-23 05:20:02	2022-11-23 05:20:02	35
807	\N	\N	2	5	2022-11-23 09:32:28	2022-11-23 09:32:33	1669180323KAEz.mp3	\N		1	2022-11-23 05:20:02	2022-11-23 05:20:02	35
808	\N	\N	2	4	2022-11-23 09:32:37	2022-11-23 09:32:41	1669180323oRGB.mp3	\N		1	2022-11-23 05:20:02	2022-11-23 05:20:02	35
809	\N	\N	2	\N	2022-11-23 09:34:26	2022-11-23 09:34:26	1669180323HCV3.mp3	\N		1	2022-11-23 05:20:02	2022-11-23 05:20:02	35
810	\N	\N	2	10	2022-11-23 09:33:54	2022-11-23 09:34:04	166918032329Wj.mp3	\N		1	2022-11-23 05:20:02	2022-11-23 05:20:02	35
811	\N	\N	2	3	2022-11-23 09:34:26	2022-11-23 09:34:29	1669180323ZbPq.mp3	\N		1	2022-11-23 05:20:02	2022-11-23 05:20:02	35
812	\N	\N	2	15	2022-11-23 09:34:32	2022-11-23 09:34:47	1669180323K0dd.mp3	\N		1	2022-11-23 05:20:02	2022-11-23 05:20:02	35
813	\N	\N	2	7	2022-11-23 09:35:12	2022-11-23 09:35:19	1669180323a4go.mp3	\N		1	2022-11-23 05:20:02	2022-11-23 05:20:02	35
814	\N	\N	2	8	2022-11-23 09:35:56	2022-11-23 09:36:04	1669180323W2Cj.mp3	\N		1	2022-11-23 05:20:02	2022-11-23 05:20:02	35
815	\N	\N	2	16	2022-11-23 09:36:05	2022-11-23 09:36:21	1669180323S47V.mp3	\N		1	2022-11-23 05:20:02	2022-11-23 05:20:02	35
816	\N	\N	2	14	2022-11-23 09:36:31	2022-11-23 09:36:45	16691803233iIs.mp3	\N		1	2022-11-23 05:20:02	2022-11-23 05:20:02	35
817	\N	\N	2	2	2022-11-23 09:37:42	2022-11-23 09:37:44	1669180323O2r5.mp3	\N		1	2022-11-23 05:20:02	2022-11-23 05:20:02	35
818	\N	\N	2	21	2022-11-23 09:37:16	2022-11-23 09:37:37	1669180323nbQY.mp3	\N		1	2022-11-23 05:20:02	2022-11-23 05:20:02	35
819	\N	\N	2	6	2022-11-23 09:37:53	2022-11-23 09:37:59	1669180323XpKe.mp3	\N		1	2022-11-23 05:20:02	2022-11-23 05:20:02	35
820	\N	\N	2	15	2022-11-23 09:38:44	2022-11-23 09:38:59	1669180323NFhV.mp3	\N		1	2022-11-23 05:20:02	2022-11-23 05:20:02	35
821	\N	\N	2	24	2022-11-23 09:39:15	2022-11-23 09:39:39	1669180323qBjs.mp3	\N		1	2022-11-23 05:20:02	2022-11-23 05:20:02	35
822	\N	\N	2	8	2022-11-23 09:40:08	2022-11-23 09:40:16	1669180323wKOX.mp3	\N		1	2022-11-23 05:20:02	2022-11-23 05:20:02	35
823	\N	\N	2	24	2022-11-23 09:40:20	2022-11-23 09:40:44	166918032397Ni.mp3	\N		1	2022-11-23 05:20:02	2022-11-23 05:20:02	35
824	\N	\N	2	2	2022-11-23 09:40:59	2022-11-23 09:41:01	1669180323Yiw9.mp3	\N		1	2022-11-23 05:20:02	2022-11-23 05:20:02	35
825	\N	\N	2	18	2022-11-23 09:41:22	2022-11-23 09:41:40	1669180323fKIa.mp3	\N		1	2022-11-23 05:20:02	2022-11-23 05:20:02	35
826	\N	\N	2	\N	2022-11-23 09:44:39	2022-11-23 09:44:39	1669180323FIIQ.mp3	\N		1	2022-11-23 05:20:02	2022-11-23 05:20:02	35
827	\N	\N	2	20	2022-11-23 09:44:11	2022-11-23 09:44:31	1669180323zRuO.mp3	\N		1	2022-11-23 05:20:02	2022-11-23 05:20:02	35
828	\N	\N	2	18	2022-11-23 09:44:51	2022-11-23 09:45:09	1669180323fenZ.mp3	\N		1	2022-11-23 05:20:02	2022-11-23 05:20:02	35
829	\N	\N	2	20	2022-11-23 09:45:14	2022-11-23 09:45:34	1669180323W6HX.mp3	\N		1	2022-11-23 05:20:02	2022-11-23 05:20:02	35
830	\N	\N	2	13	2022-11-23 09:46:05	2022-11-23 09:46:18	16691803232sT2.mp3	\N		1	2022-11-23 05:20:02	2022-11-23 05:20:02	35
831	\N	\N	2	16	2022-11-23 09:47:20	2022-11-23 09:47:36	1669180323PD97.mp3	\N		1	2022-11-23 05:20:02	2022-11-23 05:20:02	35
832	\N	\N	2	16	2022-11-23 09:47:41	2022-11-23 09:47:57	1669180323Dg15.mp3	\N		1	2022-11-23 05:20:02	2022-11-23 05:20:02	35
833	\N	\N	2	18	2022-11-23 09:48:01	2022-11-23 09:48:19	1669180323KeAV.mp3	\N		1	2022-11-23 05:20:02	2022-11-23 05:20:02	35
834	\N	\N	2	22	2022-11-23 09:48:42	2022-11-23 09:49:04	1669180323ME6d.mp3	\N		1	2022-11-23 05:20:02	2022-11-23 05:20:02	35
835	\N	\N	2	27	2022-11-23 09:54:54	2022-11-23 09:55:21	1669180323YD13.mp3	\N		1	2022-11-23 05:20:02	2022-11-23 05:20:02	35
836	\N	\N	2	\N	2022-11-23 10:16:12	2022-11-23 10:16:12	1669180323JtPQ.mp3	\N		1	2022-11-23 05:20:02	2022-11-23 05:20:02	35
837	\N	\N	2	17	2022-11-23 10:55:12	2022-11-23 10:55:29	1669180324QiE2.mp3	\N		1	2022-11-23 05:20:02	2022-11-23 05:20:02	35
838	\N	\N	2	1	2022-11-23 11:05:16	2022-11-23 11:05:17	1669180324ItEF.mp3	\N		1	2022-11-23 05:20:02	2022-11-23 05:20:02	35
839	\N	\N	2	4	2022-11-23 11:05:29	2022-11-23 11:05:33	1669180324mCB0.mp3	\N		1	2022-11-23 05:20:02	2022-11-23 05:20:02	35
840	\N	\N	2	10	2022-11-23 11:05:36	2022-11-23 11:05:46	1669180324ig1I.mp3	\N		1	2022-11-23 05:20:02	2022-11-23 05:20:02	35
841	\N	\N	2	25	2022-11-23 11:11:57	2022-11-23 11:12:22	1669180324f8HV.mp3	\N		1	2022-11-23 05:20:02	2022-11-23 05:20:02	35
842	\N	\N	2	12	2022-11-23 11:47:27	2022-11-23 11:47:39	1669180324Cch4.mp3	\N		1	2022-11-23 05:20:02	2022-11-23 05:20:02	35
843	\N	\N	2	11	2022-11-23 11:47:44	2022-11-23 11:47:55	1669180324c9tj.mp3	\N		1	2022-11-23 05:20:02	2022-11-23 05:20:02	35
844	\N	\N	2	10	2022-11-23 11:48:27	2022-11-23 11:48:37	1669180324vePz.mp3	\N		1	2022-11-23 05:20:02	2022-11-23 05:20:02	35
845	\N	\N	2	5	2022-11-23 11:48:41	2022-11-23 11:48:46	1669180324dSYB.mp3	\N		1	2022-11-23 05:20:02	2022-11-23 05:20:02	35
846	\N	\N	2	4	2022-11-23 11:48:49	2022-11-23 11:48:53	1669180324O9tJ.mp3	\N		1	2022-11-23 05:20:02	2022-11-23 05:20:02	35
847	\N	\N	2	12	2022-11-23 11:49:35	2022-11-23 11:49:47	1669180324Z8qH.mp3	\N		1	2022-11-23 05:20:02	2022-11-23 05:20:02	35
848	\N	\N	2	14	2022-11-23 14:06:56	2022-11-23 14:07:10	1669183630PJYS.mp3	\N		1	2022-11-23 06:10:01	2022-11-23 06:10:01	35
849	\N	\N	2	5	2022-11-23 14:07:16	2022-11-23 14:07:21	1669183641paIE.mp3	\N		1	2022-11-23 06:10:01	2022-11-23 06:10:01	35
850	\N	\N	2	1	2022-11-23 14:07:29	2022-11-23 14:07:30	1669183650yAuT.mp3	\N		1	2022-11-23 06:10:01	2022-11-23 06:10:01	35
851	\N	\N	2	21	2022-11-23 14:08:07	2022-11-23 14:08:28	1669183709r3vf.mp3	\N		1	2022-11-23 06:10:01	2022-11-23 06:10:01	35
852	\N	\N	2	3	2022-11-23 14:08:33	2022-11-23 14:08:36	1669183717I8Or.mp3	\N		1	2022-11-23 06:10:01	2022-11-23 06:10:01	35
853	\N	\N	2	1	2022-11-23 14:10:24	2022-11-23 14:10:25	1669183826IC81.mp3	\N		1	2022-11-23 06:20:02	2022-11-23 06:20:02	35
854	\N	\N	2	2	2022-11-23 14:10:45	2022-11-23 14:10:47	166918384733iH.mp3	\N		1	2022-11-23 06:20:02	2022-11-23 06:20:02	35
855	\N	\N	2	3	2022-11-23 14:11:15	2022-11-23 14:11:18	16691838796ZI3.mp3	\N		1	2022-11-23 06:20:02	2022-11-23 06:20:02	35
856	\N	\N	2	2	2022-11-23 14:11:42	2022-11-23 14:11:44	1669183905sQr8.mp3	\N		1	2022-11-23 06:20:02	2022-11-23 06:20:02	35
857	\N	\N	2	7	2022-11-23 14:13:54	2022-11-23 14:14:01	1669184042eGAt.mp3	\N		1	2022-11-23 06:20:02	2022-11-23 06:20:02	35
858	\N	\N	2	\N	2022-11-23 14:33:12	2022-11-23 14:33:12	1669185193qIPm.mp3	\N		1	2022-11-23 06:40:01	2022-11-23 06:40:01	35
859	\N	\N	2	6	2022-11-23 14:49:25	2022-11-23 14:49:31	1669186171nl1O.mp3	\N		1	2022-11-23 06:50:01	2022-11-23 06:50:01	35
860	\N	\N	2	14	2022-11-23 14:49:51	2022-11-23 14:50:05	16691862063IQo.mp3	\N		1	2022-11-23 07:00:02	2022-11-23 07:00:02	35
861	\N	\N	2	22	2022-11-23 14:50:28	2022-11-23 14:50:50	1669186251t7Y3.mp3	\N		1	2022-11-23 07:00:02	2022-11-23 07:00:02	35
862	\N	\N	2	5	2022-11-23 14:51:20	2022-11-23 14:51:25	1669186286MOpM.mp3	\N		1	2022-11-23 07:00:02	2022-11-23 07:00:02	35
863	\N	\N	2	24	2022-11-23 14:52:26	2022-11-23 14:52:50	16691863718ehC.mp3	\N		1	2022-11-23 07:00:02	2022-11-23 07:00:02	35
864	\N	\N	2	8	2022-11-23 14:53:25	2022-11-23 14:53:33	1669186413nSwG.mp3	\N		1	2022-11-23 07:00:02	2022-11-23 07:00:02	35
865	\N	\N	2	10	2022-11-23 14:57:12	2022-11-23 14:57:22	16691866430dYH.mp3	\N		1	2022-11-23 07:00:02	2022-11-23 07:00:02	35
866	\N	\N	2	\N	2022-11-23 15:03:30	2022-11-23 15:03:30	1669187011cLgi.mp3	\N		1	2022-11-23 07:10:02	2022-11-23 07:10:02	35
867	\N	\N	2	8	2022-11-23 15:24:24	2022-11-23 15:24:32	16691882728aKR.mp3	\N		1	2022-11-23 07:30:02	2022-11-23 07:30:02	35
868	\N	\N	2	8	2022-11-23 15:25:27	2022-11-23 15:25:35	1669188336QYVu.mp3	\N		1	2022-11-23 07:30:02	2022-11-23 07:30:02	35
869	\N	\N	2	9	2022-11-23 15:25:38	2022-11-23 15:25:47	1669188348vhJX.mp3	\N		1	2022-11-23 07:30:02	2022-11-23 07:30:02	35
870	\N	\N	2	8	2022-11-23 15:25:57	2022-11-23 15:26:05	1669188366oebp.mp3	\N		1	2022-11-23 07:30:02	2022-11-23 07:30:02	35
871	\N	\N	2	1	2022-11-24 11:35:31	2022-11-24 11:35:32	1669260932EdAm.mp3	\N		1	2022-11-24 03:40:01	2022-11-24 03:40:01	35
872	\N	\N	2	\N	2022-11-24 11:35:34	2022-11-24 11:35:34	1669260935TiZj.mp3	\N		1	2022-11-24 03:40:01	2022-11-24 03:40:01	35
873	\N	\N	2	3	2022-11-24 11:35:36	2022-11-24 11:35:39	1669260939ixhk.mp3	\N		1	2022-11-24 03:40:01	2022-11-24 03:40:01	35
874	\N	\N	2	1	2022-11-24 11:35:45	2022-11-24 11:35:46	1669260946jDkj.mp3	\N		1	2022-11-24 03:40:01	2022-11-24 03:40:01	35
875	\N	\N	2	\N	2022-11-24 11:35:49	2022-11-24 11:35:49	1669260950O3vn.mp3	\N		1	2022-11-24 03:40:01	2022-11-24 03:40:01	35
876	\N	\N	2	4	2022-11-24 13:39:42	2022-11-24 13:39:46	1669268387TX6e.mp3	\N		1	2022-11-24 05:40:02	2022-11-24 05:40:02	35
877	\N	\N	2	1	2022-11-24 13:40:02	2022-11-24 13:40:03	1669268404eoov.mp3	\N		1	2022-11-24 05:50:01	2022-11-24 05:50:01	35
878	\N	\N	2	1	2022-11-24 13:40:04	2022-11-24 13:40:05	1669268406HqJj.mp3	\N		1	2022-11-24 05:50:01	2022-11-24 05:50:01	35
879	\N	\N	2	2	2022-11-25 13:57:23	2022-11-25 13:57:25	1669355845yvOY.mp3	\N		1	2022-11-25 06:00:01	2022-11-25 06:00:01	35
880	\N	\N	2	\N	2022-11-25 17:05:01	2022-11-25 17:05:01	1669367102YGul.mp3	\N		1	2022-11-25 09:10:02	2022-11-25 09:10:02	35
881	\N	\N	2	1	2022-11-25 17:10:47	2022-11-25 17:10:48	1669367449VjAM.mp3	\N		1	2022-11-25 09:20:01	2022-11-25 09:20:01	35
882	\N	\N	2	1	2022-11-25 17:20:51	2022-11-25 17:20:52	1669368052U97j.mp3	\N		1	2022-11-25 09:30:02	2022-11-25 09:30:02	35
883	\N	\N	2	\N	2022-11-28 13:19:54	2022-11-28 13:19:54	1669612794flfc.mp3	\N		1	2022-11-28 05:20:02	2022-11-28 05:20:02	35
884	\N	\N	2	\N	2022-11-28 13:25:19	2022-11-28 13:25:19	1669613119XnsQ.mp3	\N		1	2022-11-28 05:30:02	2022-11-28 05:30:02	35
885	\N	\N	2	2	2022-11-28 13:28:06	2022-11-28 13:28:08	1669613288iy9h.mp3	\N		1	2022-11-28 05:30:02	2022-11-28 05:30:02	35
886	\N	\N	2	1	2022-11-28 13:28:14	2022-11-28 13:28:15	1669613296KWPH.mp3	\N		1	2022-11-28 05:30:02	2022-11-28 05:30:02	35
887	\N	\N	2	1	2022-11-28 13:28:20	2022-11-28 13:28:21	1669613302S5h0.mp3	\N		1	2022-11-28 05:30:02	2022-11-28 05:30:02	35
888	\N	\N	2	\N	2022-11-28 13:31:08	2022-11-28 13:31:08	1669613469s01z.mp3	\N		1	2022-11-28 05:40:02	2022-11-28 05:40:02	35
889	\N	\N	2	\N	2022-11-28 13:34:09	2022-11-28 13:34:09	1669613650iRZV.mp3	\N		1	2022-11-28 05:40:02	2022-11-28 05:40:02	35
890	\N	\N	2	1	2022-11-28 13:47:18	2022-11-28 13:47:19	1669614439oh9X.mp3	\N		1	2022-11-28 05:50:01	2022-11-28 05:50:01	35
891	\N	\N	2	1	2022-11-28 13:47:20	2022-11-28 13:47:21	1669614441uJSz.mp3	\N		1	2022-11-28 05:50:01	2022-11-28 05:50:01	35
892	\N	\N	2	\N	2022-11-28 13:47:23	2022-11-28 13:47:23	1669614444tTi0.mp3	\N		1	2022-11-28 05:50:01	2022-11-28 05:50:01	35
893	\N	\N	2	3	2022-11-28 13:47:52	2022-11-28 13:47:55	1669614475QjNZ.mp3	\N		1	2022-11-28 05:50:01	2022-11-28 05:50:01	35
894	\N	\N	2	3	2022-11-28 13:47:56	2022-11-28 13:47:59	1669614479eeJN.mp3	\N		1	2022-11-28 05:50:01	2022-11-28 05:50:01	35
895	\N	\N	2	3	2022-11-28 13:48:01	2022-11-28 13:48:04	1669614484xRvh.mp3	\N		1	2022-11-28 05:50:01	2022-11-28 05:50:01	35
896	\N	\N	2	3	2022-11-28 13:48:06	2022-11-28 13:48:09	16696144898Mvg.mp3	\N		1	2022-11-28 05:50:01	2022-11-28 05:50:01	35
897	\N	\N	2	2	2022-11-28 13:48:11	2022-11-28 13:48:13	1669614493ClDV.mp3	\N		1	2022-11-28 05:50:01	2022-11-28 05:50:01	35
898	\N	\N	2	3	2022-11-28 13:48:18	2022-11-28 13:48:21	1669614501L535.mp3	\N		1	2022-11-28 05:50:01	2022-11-28 05:50:01	35
899	\N	\N	2	\N	2022-11-28 13:50:17	2022-11-28 13:50:17	1669614618xtYt.mp3	\N		1	2022-11-28 06:00:02	2022-11-28 06:00:02	35
900	\N	\N	2	2	2022-11-28 13:50:32	2022-11-28 13:50:34	1669614635IFUu.mp3	\N		1	2022-11-28 06:00:02	2022-11-28 06:00:02	35
901	\N	\N	2	2	2022-11-28 13:50:37	2022-11-28 13:50:39	16696146405AXA.mp3	\N		1	2022-11-28 06:00:02	2022-11-28 06:00:02	35
902	\N	\N	2	5	2022-11-28 13:50:55	2022-11-28 13:51:00	1669614661xxSr.mp3	\N		1	2022-11-28 06:00:02	2022-11-28 06:00:02	35
903	\N	\N	2	3	2022-11-28 13:51:02	2022-11-28 13:51:05	16696146669LR3.mp3	\N		1	2022-11-28 06:00:02	2022-11-28 06:00:02	35
904	\N	\N	2	\N	2022-11-28 13:51:36	2022-11-28 13:51:36	1669614696oxTx.mp3	\N		1	2022-11-28 06:00:02	2022-11-28 06:00:02	35
905	\N	\N	2	2	2022-11-28 13:52:16	2022-11-28 13:52:18	1669614739kyxC.mp3	\N		1	2022-11-28 06:00:02	2022-11-28 06:00:02	35
906	\N	\N	2	3	2022-11-28 13:52:20	2022-11-28 13:52:23	1669614743ai7O.mp3	\N		1	2022-11-28 06:00:02	2022-11-28 06:00:02	35
907	\N	\N	2	4	2022-11-28 13:52:32	2022-11-28 13:52:36	1669614757ZQgh.mp3	\N		1	2022-11-28 06:00:02	2022-11-28 06:00:02	35
908	\N	\N	2	3	2022-11-28 13:52:39	2022-11-28 13:52:42	1669614763SD1s.mp3	\N		1	2022-11-28 06:00:02	2022-11-28 06:00:02	35
909	\N	\N	2	2	2022-11-28 13:53:07	2022-11-28 13:53:09	1669614790qfku.mp3	\N		1	2022-11-28 06:00:02	2022-11-28 06:00:02	35
910	\N	\N	2	3	2022-11-28 13:53:22	2022-11-28 13:53:25	16696148066rBT.mp3	\N		1	2022-11-28 06:00:02	2022-11-28 06:00:02	35
911	\N	\N	2	2	2022-11-28 13:53:28	2022-11-28 13:53:30	1669614811Kr02.mp3	\N		1	2022-11-28 06:00:02	2022-11-28 06:00:02	35
912	\N	\N	2	3	2022-11-28 13:53:48	2022-11-28 13:53:51	16696148327x9a.mp3	\N		1	2022-11-28 06:00:02	2022-11-28 06:00:02	35
913	\N	\N	2	4	2022-11-28 13:53:53	2022-11-28 13:53:57	1669614837cjK9.mp3	\N		1	2022-11-28 06:00:02	2022-11-28 06:00:02	35
914	\N	\N	2	2	2022-11-28 13:54:01	2022-11-28 13:54:03	1669614844JWHh.mp3	\N		1	2022-11-28 06:00:02	2022-11-28 06:00:02	35
915	\N	\N	2	3	2022-11-28 13:54:22	2022-11-28 13:54:25	1669614866LlbN.mp3	\N		1	2022-11-28 06:00:02	2022-11-28 06:00:02	35
916	\N	\N	2	1	2022-11-28 13:54:34	2022-11-28 13:54:35	1669614875T9uv.mp3	\N		1	2022-11-28 06:00:02	2022-11-28 06:00:02	35
917	\N	\N	2	1	2022-11-28 13:54:37	2022-11-28 13:54:38	1669614879o2c9.mp3	\N		1	2022-11-28 06:00:02	2022-11-28 06:00:02	35
918	\N	\N	2	3	2022-11-28 13:54:40	2022-11-28 13:54:43	1669614883Tbod.mp3	\N		1	2022-11-28 06:00:02	2022-11-28 06:00:02	35
919	\N	\N	2	1	2022-11-28 13:54:44	2022-11-28 13:54:45	1669614886ZeIj.mp3	\N		1	2022-11-28 06:00:02	2022-11-28 06:00:02	35
920	\N	\N	2	2	2022-11-28 13:54:50	2022-11-28 13:54:52	1669614892d1GV.mp3	\N		1	2022-11-28 06:00:02	2022-11-28 06:00:02	35
921	\N	\N	2	\N	2022-11-28 13:55:10	2022-11-28 13:55:10	1669614911WD51.mp3	\N		1	2022-11-28 06:00:02	2022-11-28 06:00:02	35
922	\N	\N	2	1	2022-11-28 13:55:12	2022-11-28 13:55:13	1669614914Y7AK.mp3	\N		1	2022-11-28 06:00:02	2022-11-28 06:00:02	35
923	\N	\N	2	1	2022-11-28 13:55:16	2022-11-28 13:55:17	1669614918rhZQ.mp3	\N		1	2022-11-28 06:00:02	2022-11-28 06:00:02	35
924	\N	\N	2	2	2022-11-28 13:55:21	2022-11-28 13:55:23	1669614923uuMx.mp3	\N		1	2022-11-28 06:00:02	2022-11-28 06:00:02	35
925	\N	\N	2	3	2022-11-28 13:56:35	2022-11-28 13:56:38	16696149997bE0.mp3	\N		1	2022-11-28 06:00:02	2022-11-28 06:00:02	35
926	\N	\N	2	4	2022-11-28 14:04:23	2022-11-28 14:04:27	1669615467qA0o.mp3	\N		1	2022-11-28 06:10:02	2022-11-28 06:10:02	35
927	\N	\N	2	14	2022-11-28 14:04:34	2022-11-28 14:04:48	166961548831FW.mp3	\N		1	2022-11-28 06:10:02	2022-11-28 06:10:02	35
928	\N	\N	2	16	2022-11-28 14:04:53	2022-11-28 14:05:09	16696155097KIf.mp3	\N		1	2022-11-28 06:10:02	2022-11-28 06:10:02	35
929	\N	\N	2	2	2022-11-28 14:05:16	2022-11-28 14:05:18	1669615518Gw6M.mp3	\N		1	2022-11-28 06:10:02	2022-11-28 06:10:02	35
930	\N	\N	2	1	2022-11-28 14:05:20	2022-11-28 14:05:21	1669615521rNVZ.mp3	\N		1	2022-11-28 06:10:02	2022-11-28 06:10:02	35
931	\N	\N	2	1	2022-11-28 14:05:31	2022-11-28 14:05:32	16696155324XOe.mp3	\N		1	2022-11-28 06:10:02	2022-11-28 06:10:02	35
932	\N	\N	2	1	2022-11-28 14:05:49	2022-11-28 14:05:50	1669615550zmTr.mp3	\N		1	2022-11-28 06:10:02	2022-11-28 06:10:02	35
933	\N	\N	2	5	2022-11-28 14:05:50	2022-11-28 14:05:55	16696155555LHi.mp3	\N		1	2022-11-28 06:10:02	2022-11-28 06:10:02	35
934	\N	\N	2	14	2022-11-28 14:06:00	2022-11-28 14:06:14	16696155752AXh.mp3	\N		1	2022-11-28 06:10:02	2022-11-28 06:10:02	35
935	\N	\N	2	4	2022-11-28 14:06:27	2022-11-28 14:06:31	1669615592w0c7.mp3	\N		1	2022-11-28 06:10:02	2022-11-28 06:10:02	35
936	\N	\N	2	1	2022-11-28 14:06:32	2022-11-28 14:06:33	1669615594WiYB.mp3	\N		1	2022-11-28 06:10:02	2022-11-28 06:10:02	35
937	\N	\N	2	\N	2022-11-28 17:03:21	2022-11-28 17:03:21	1669626201PiwY.mp3	\N		1	2022-11-28 09:10:02	2022-11-28 09:10:02	35
938	\N	\N	2	\N	2022-11-29 09:04:05	2022-11-29 09:04:05	1669683846Jqj8.mp3	\N		1	2022-11-29 01:10:02	2022-11-29 01:10:02	35
939	\N	\N	2	2	2022-11-29 09:04:06	2022-11-29 09:04:08	1669683849sn6Q.mp3	\N		1	2022-11-29 01:10:02	2022-11-29 01:10:02	35
940	\N	\N	2	2	2022-11-29 09:04:15	2022-11-29 09:04:17	1669683857oLcb.mp3	\N		1	2022-11-29 01:10:02	2022-11-29 01:10:02	35
941	\N	\N	2	1	2022-11-29 09:04:41	2022-11-29 09:04:42	1669683883VHLB.mp3	\N		1	2022-11-29 01:10:02	2022-11-29 01:10:02	35
942	\N	\N	2	1	2022-11-29 09:04:45	2022-11-29 09:04:46	1669683887Zg3z.mp3	\N		1	2022-11-29 01:10:02	2022-11-29 01:10:02	35
943	\N	\N	2	\N	2022-11-29 09:04:51	2022-11-29 09:04:51	1669683892QvJJ.mp3	\N		1	2022-11-29 01:10:02	2022-11-29 01:10:02	35
944	\N	\N	2	1	2022-11-29 09:04:52	2022-11-29 09:04:53	16696838942RKE.mp3	\N		1	2022-11-29 01:10:02	2022-11-29 01:10:02	35
945	\N	\N	2	1	2022-11-29 09:04:58	2022-11-29 09:04:59	1669683900qV2d.mp3	\N		1	2022-11-29 01:10:02	2022-11-29 01:10:02	35
946	\N	\N	2	\N	2022-11-29 09:05:03	2022-11-29 09:05:03	1669683904jAt6.mp3	\N		1	2022-11-29 01:10:02	2022-11-29 01:10:02	35
947	\N	\N	2	3	2022-11-29 09:10:16	2022-11-29 09:10:19	16696842209L1v.mp3	\N		1	2022-11-29 01:20:01	2022-11-29 01:20:01	35
948	\N	\N	2	4	2022-11-29 09:10:25	2022-11-29 09:10:29	1669684229pxuG.mp3	\N		1	2022-11-29 01:20:01	2022-11-29 01:20:01	35
949	\N	\N	2	4	2022-11-29 09:10:30	2022-11-29 09:10:34	1669684234aQ79.mp3	\N		1	2022-11-29 01:20:01	2022-11-29 01:20:01	35
950	\N	\N	2	9	2022-11-29 09:10:39	2022-11-29 09:10:48	16696842487OlK.mp3	\N		1	2022-11-29 01:20:01	2022-11-29 01:20:01	35
951	\N	\N	2	3	2022-11-29 09:11:03	2022-11-29 09:11:06	1669684266eGXo.mp3	\N		1	2022-11-29 01:20:01	2022-11-29 01:20:01	35
952	\N	\N	2	6	2022-11-29 09:11:08	2022-11-29 09:11:14	1669684274wYc3.mp3	\N		1	2022-11-29 01:20:01	2022-11-29 01:20:01	35
953	\N	\N	2	\N	2022-11-29 11:37:08	2022-11-29 11:37:08	1669693029cp72.mp3	\N		1	2022-11-29 03:40:02	2022-11-29 03:40:02	35
954	\N	\N	2	1	2022-11-29 11:37:09	2022-11-29 11:37:10	1669693030661U.mp3	\N		1	2022-11-29 03:40:02	2022-11-29 03:40:02	35
955	\N	\N	2	1	2022-11-29 11:37:30	2022-11-29 11:37:31	1669693051qo6t.mp3	\N		1	2022-11-29 03:40:02	2022-11-29 03:40:02	35
956	\N	\N	2	1	2022-11-29 11:37:43	2022-11-29 11:37:44	1669693064WlIg.mp3	\N		1	2022-11-29 03:40:02	2022-11-29 03:40:02	35
957	\N	\N	2	1	2022-11-29 11:37:46	2022-11-29 11:37:47	1669693067rbYj.mp3	\N		1	2022-11-29 03:40:02	2022-11-29 03:40:02	35
958	\N	\N	2	3	2022-11-29 11:37:50	2022-11-29 11:37:53	16696930730Hlb.mp3	\N		1	2022-11-29 03:40:02	2022-11-29 03:40:02	35
959	\N	\N	2	1	2022-11-29 11:38:05	2022-11-29 11:38:06	1669693086EGsG.mp3	\N		1	2022-11-29 03:40:02	2022-11-29 03:40:02	35
960	\N	\N	2	\N	2022-11-29 11:38:17	2022-11-29 11:38:17	1669693097SZwd.mp3	\N		1	2022-11-29 03:40:02	2022-11-29 03:40:02	35
961	\N	\N	2	1	2022-11-29 11:38:25	2022-11-29 11:38:26	1669693106rgUG.mp3	\N		1	2022-11-29 03:40:02	2022-11-29 03:40:02	35
962	\N	\N	2	2	2022-11-29 11:38:26	2022-11-29 11:38:28	16696931082A7B.mp3	\N		1	2022-11-29 03:40:02	2022-11-29 03:40:02	35
963	\N	\N	2	2	2022-11-29 11:54:01	2022-11-29 11:54:03	1669694043KQVp.mp3	\N		1	2022-11-29 04:00:01	2022-11-29 04:00:01	35
964	\N	\N	2	\N	2022-11-29 11:54:05	2022-11-29 11:54:05	1669694046XDF7.mp3	\N		1	2022-11-29 04:00:01	2022-11-29 04:00:01	35
965	\N	\N	2	2	2022-11-29 13:16:12	2022-11-29 13:16:14	1669698975DjB6.mp3	\N		1	2022-11-29 05:20:01	2022-11-29 05:20:01	35
966	\N	\N	2	1	2022-11-29 13:16:18	2022-11-29 13:16:19	1669698980lSBW.mp3	\N		1	2022-11-29 05:20:01	2022-11-29 05:20:01	35
967	\N	\N	2	3	2022-11-29 13:16:19	2022-11-29 13:16:22	1669698983mm6n.mp3	\N		1	2022-11-29 05:20:01	2022-11-29 05:20:01	35
968	\N	\N	2	5	2022-11-29 13:16:23	2022-11-29 13:16:28	1669698989RtvC.mp3	\N		1	2022-11-29 05:20:01	2022-11-29 05:20:01	35
969	\N	\N	2	3	2022-11-29 13:16:30	2022-11-29 13:16:33	1669698993EcJw.mp3	\N		1	2022-11-29 05:20:01	2022-11-29 05:20:01	35
970	\N	\N	2	2	2022-11-29 13:25:46	2022-11-29 13:25:48	1669699548K2g4.mp3	\N		1	2022-11-29 05:30:02	2022-11-29 05:30:02	35
971	\N	\N	2	\N	2022-11-29 14:07:51	2022-11-29 14:07:51	1669702072RhZZ.mp3	\N		1	2022-11-29 06:10:02	2022-11-29 06:10:02	35
972	\N	\N	2	1	2022-11-29 14:08:18	2022-11-29 14:08:19	1669702100d68k.mp3	\N		1	2022-11-29 06:10:02	2022-11-29 06:10:02	35
973	\N	\N	2	6	2022-11-29 14:08:19	2022-11-29 14:08:25	1669702105egwC.mp3	\N		1	2022-11-29 06:10:02	2022-11-29 06:10:02	35
974	\N	\N	2	\N	2022-11-29 14:11:18	2022-11-29 14:11:18	1669702278q0KC.mp3	\N		1	2022-11-29 06:20:02	2022-11-29 06:20:02	35
975	\N	\N	2	3	2022-11-29 14:11:20	2022-11-29 14:11:23	1669702283OaIg.mp3	\N		1	2022-11-29 06:20:02	2022-11-29 06:20:02	35
976	\N	\N	2	4	2022-11-29 14:11:30	2022-11-29 14:11:34	1669702295wF16.mp3	\N		1	2022-11-29 06:20:02	2022-11-29 06:20:02	35
977	\N	\N	2	3	2022-11-29 14:11:37	2022-11-29 14:11:40	1669702301qFH6.mp3	\N		1	2022-11-29 06:20:02	2022-11-29 06:20:02	35
978	\N	\N	2	3	2022-11-29 14:16:04	2022-11-29 14:16:07	1669702568IQzA.mp3	\N		1	2022-11-29 06:20:02	2022-11-29 06:20:02	35
979	\N	\N	2	1	2022-11-29 14:16:12	2022-11-29 14:16:13	1669702574Calk.mp3	\N		1	2022-11-29 06:20:02	2022-11-29 06:20:02	35
980	\N	\N	2	10	2022-11-29 14:16:13	2022-11-29 14:16:23	1669702584Sr9A.mp3	\N		1	2022-11-29 06:20:02	2022-11-29 06:20:02	35
981	\N	\N	2	1	2022-11-29 14:16:36	2022-11-29 14:16:37	16697025980fEK.mp3	\N		1	2022-11-29 06:20:02	2022-11-29 06:20:02	35
982	\N	\N	2	2	2022-11-29 14:16:37	2022-11-29 14:16:39	1669702600iao2.mp3	\N		1	2022-11-29 06:20:02	2022-11-29 06:20:02	35
983	\N	\N	2	1	2022-11-29 14:17:41	2022-11-29 14:17:42	1669702663kl5n.mp3	\N		1	2022-11-29 06:20:02	2022-11-29 06:20:02	35
984	\N	\N	2	2	2022-11-29 14:17:42	2022-11-29 14:17:44	1669702665hnxT.mp3	\N		1	2022-11-29 06:20:02	2022-11-29 06:20:02	35
985	\N	\N	2	1	2022-11-29 14:25:12	2022-11-29 14:25:13	16697031131AWK.mp3	\N		1	2022-11-29 06:30:01	2022-11-29 06:30:01	35
986	\N	\N	2	2	2022-11-29 14:25:45	2022-11-29 14:25:47	1669703148m4iV.mp3	\N		1	2022-11-29 06:30:01	2022-11-29 06:30:01	35
987	\N	\N	2	2	2022-11-29 14:25:48	2022-11-29 14:25:50	1669703151XMtp.mp3	\N		1	2022-11-29 06:30:01	2022-11-29 06:30:01	35
988	\N	\N	2	\N	2022-11-29 15:00:44	2022-11-29 15:00:44	16697052456Yys.mp3	\N		1	2022-11-29 07:10:01	2022-11-29 07:10:01	35
989	\N	\N	2	\N	2022-11-29 15:42:59	2022-11-29 15:42:59	1669707779NZeJ.mp3	\N		1	2022-11-29 07:50:02	2022-11-29 07:50:02	35
990	\N	\N	2	7	2022-11-30 10:02:59	2022-11-30 10:03:06	16697737863sb3.mp3	\N		1	2022-11-30 02:10:01	2022-11-30 02:10:01	35
991	\N	\N	2	1	2022-11-30 10:03:13	2022-11-30 10:03:14	1669773794MWGA.mp3	\N		1	2022-11-30 02:10:01	2022-11-30 02:10:01	35
992	\N	\N	2	3	2022-11-30 10:05:52	2022-11-30 10:05:55	1669773956ILeO.mp3	\N		1	2022-11-30 02:10:01	2022-11-30 02:10:01	35
993	\N	\N	2	\N	2022-11-30 10:05:56	2022-11-30 10:05:56	1669773957fliL.mp3	\N		1	2022-11-30 02:10:01	2022-11-30 02:10:01	35
994	\N	\N	2	1	2022-11-30 10:06:04	2022-11-30 10:06:05	1669773966lqhd.mp3	\N		1	2022-11-30 02:10:01	2022-11-30 02:10:01	35
995	\N	\N	2	\N	2022-11-30 10:19:46	2022-11-30 10:19:46	1669774786KcfP.mp3	\N		1	2022-11-30 02:20:02	2022-11-30 02:20:02	35
996	\N	\N	2	1	2022-11-30 12:52:55	2022-11-30 12:52:56	1669783976daQp.mp3	\N		1	2022-11-30 05:00:01	2022-11-30 05:00:01	35
997	\N	\N	2	2	2022-11-30 12:52:57	2022-11-30 12:52:59	1669783979yd3u.mp3	\N		1	2022-11-30 05:00:01	2022-11-30 05:00:01	35
998	\N	\N	2	3	2022-11-30 12:53:01	2022-11-30 12:53:04	1669783984bEXt.mp3	\N		1	2022-11-30 05:00:01	2022-11-30 05:00:01	35
999	\N	\N	2	3	2022-11-30 12:53:06	2022-11-30 12:53:09	1669783989sOa7.mp3	\N		1	2022-11-30 05:00:01	2022-11-30 05:00:01	35
1000	\N	\N	2	1	2022-11-30 12:53:11	2022-11-30 12:53:12	166978399237av.mp3	\N		1	2022-11-30 05:00:01	2022-11-30 05:00:01	35
1001	\N	\N	2	\N	2022-11-30 12:53:18	2022-11-30 12:53:18	1669783998eMQ2.mp3	\N		1	2022-11-30 05:00:01	2022-11-30 05:00:01	35
1002	\N	\N	2	1	2022-11-30 12:53:24	2022-11-30 12:53:25	1669784006O3TX.mp3	\N		1	2022-11-30 05:00:01	2022-11-30 05:00:01	35
1003	\N	\N	2	\N	2022-11-30 12:53:36	2022-11-30 12:53:36	1669784017ilAp.mp3	\N		1	2022-11-30 05:00:01	2022-11-30 05:00:01	35
1004	\N	\N	2	2	2022-11-30 12:53:55	2022-11-30 12:53:57	1669784038VcoU.mp3	\N		1	2022-11-30 05:00:01	2022-11-30 05:00:01	35
1005	\N	\N	2	5	2022-11-30 12:54:04	2022-11-30 12:54:09	1669784050qBtC.mp3	\N		1	2022-11-30 05:00:01	2022-11-30 05:00:01	35
1006	\N	\N	2	\N	2022-11-30 12:54:12	2022-11-30 12:54:12	1669784053y8D8.mp3	\N		1	2022-11-30 05:00:01	2022-11-30 05:00:01	35
1007	\N	\N	2	\N	2022-12-01 09:39:48	2022-12-01 09:39:48	1669858789ERup.mp3	\N		1	2022-12-01 01:40:01	2022-12-01 01:40:01	35
1008	\N	\N	2	1	2022-12-01 09:40:06	2022-12-01 09:40:07	166985880816bm.mp3	\N		1	2022-12-01 01:50:01	2022-12-01 01:50:01	35
1009	\N	\N	2	1	2022-12-01 09:41:18	2022-12-01 09:41:19	16698588803ctV.mp3	\N		1	2022-12-01 01:50:01	2022-12-01 01:50:01	35
1010	\N	\N	2	\N	2022-12-01 09:41:24	2022-12-01 09:41:24	16698588856XEd.mp3	\N		1	2022-12-01 01:50:01	2022-12-01 01:50:01	35
1011	\N	\N	2	\N	2022-12-01 09:41:27	2022-12-01 09:41:27	16698588888LY0.mp3	\N		1	2022-12-01 01:50:01	2022-12-01 01:50:01	35
1012	\N	\N	2	1	2022-12-01 09:41:29	2022-12-01 09:41:30	166985889087Q7.mp3	\N		1	2022-12-01 01:50:01	2022-12-01 01:50:01	35
1029	\N	\N	2	4	2022-12-06 10:08:14	2022-12-06 10:08:18	1670292499qZdy.mp3	\N		1	2022-12-06 02:10:02	2022-12-06 02:10:02	35
1030	\N	\N	2	6	2022-12-06 10:08:24	2022-12-06 10:08:30	1670292511wSd0.mp3	\N		1	2022-12-06 02:10:02	2022-12-06 02:10:02	35
1031	\N	\N	2	1	2022-12-06 10:08:40	2022-12-06 10:08:41	167029252194a2.mp3	\N		1	2022-12-06 02:10:02	2022-12-06 02:10:02	35
1032	\N	\N	2	3	2022-12-06 10:08:53	2022-12-06 10:08:56	1670292537eNr4.mp3	\N		1	2022-12-06 02:10:02	2022-12-06 02:10:02	35
1033	\N	\N	2	\N	2022-12-06 10:08:58	2022-12-06 10:08:58	1670292539VjPb.mp3	\N		1	2022-12-06 02:10:02	2022-12-06 02:10:02	35
1034	\N	\N	2	2	2022-12-06 10:09:01	2022-12-06 10:09:03	1670292543NDgH.mp3	\N		1	2022-12-06 02:10:02	2022-12-06 02:10:02	35
1035	\N	\N	2	3	2022-12-06 10:17:19	2022-12-06 10:17:22	1670293043cmD5.mp3	\N		1	2022-12-06 02:20:01	2022-12-06 02:20:01	35
1036	\N	\N	2	8	2022-12-06 10:18:39	2022-12-06 10:18:47	1670293128RQIu.mp3	\N		1	2022-12-06 02:20:01	2022-12-06 02:20:01	35
1037	\N	\N	2	5	2022-12-06 10:18:49	2022-12-06 10:18:54	1670293135ezR7.mp3	\N		1	2022-12-06 02:20:01	2022-12-06 02:20:01	35
1038	\N	\N	2	2	2022-12-06 10:18:56	2022-12-06 10:18:58	1670293138yDa6.mp3	\N		1	2022-12-06 02:20:01	2022-12-06 02:20:01	35
1039	\N	\N	2	5	2022-12-06 10:19:01	2022-12-06 10:19:06	1670293147sXR2.mp3	\N		1	2022-12-06 02:20:01	2022-12-06 02:20:01	35
1040	\N	\N	2	2	2022-12-06 10:28:04	2022-12-06 10:28:06	1670293687PSnY.mp3	\N		1	2022-12-06 02:30:02	2022-12-06 02:30:02	35
1041	\N	\N	2	5	2022-12-06 11:24:29	2022-12-06 11:24:34	1670297075Xv4V.mp3	\N		1	2022-12-06 03:30:02	2022-12-06 03:30:02	35
1042	\N	\N	2	7	2022-12-06 11:24:39	2022-12-06 11:24:46	1670297087HeKP.mp3	\N		1	2022-12-06 03:30:02	2022-12-06 03:30:02	35
1043	\N	\N	2	7	2022-12-06 11:25:15	2022-12-06 11:25:22	1670297123QhzM.mp3	\N		1	2022-12-06 03:30:02	2022-12-06 03:30:02	35
1044	\N	\N	2	6	2022-12-06 11:25:24	2022-12-06 11:25:30	1670297131sfmo.mp3	\N		1	2022-12-06 03:30:02	2022-12-06 03:30:02	35
1045	\N	\N	2	9	2022-12-06 11:25:36	2022-12-06 11:25:45	16702971465n3h.mp3	\N		1	2022-12-06 03:30:02	2022-12-06 03:30:02	35
1046	\N	\N	2	\N	2022-12-06 12:26:57	2022-12-06 12:26:57	1670300818kwdQ.mp3	\N		1	2022-12-06 04:30:01	2022-12-06 04:30:01	35
1047	\N	\N	2	\N	2022-12-06 12:26:58	2022-12-06 12:26:58	16703008198KH1.mp3	\N		1	2022-12-06 04:30:01	2022-12-06 04:30:01	35
1048	\N	\N	2	2	2022-12-06 12:26:59	2022-12-06 12:27:01	1670300822bqSd.mp3	\N		1	2022-12-06 04:30:01	2022-12-06 04:30:01	35
1049	\N	\N	2	\N	2022-12-07 10:34:37	2022-12-07 10:34:37	1670380478NfIF.mp3	\N		1	2022-12-07 02:40:02	2022-12-07 02:40:02	35
1050	\N	\N	2	\N	2022-12-07 11:53:29	2022-12-07 11:53:29	1670385209TXwS.mp3	\N		1	2022-12-07 04:00:02	2022-12-07 04:00:02	35
1051	\N	\N	2	1	2022-12-07 12:01:39	2022-12-07 12:01:40	1670385700jzIE.mp3	\N		1	2022-12-07 04:10:01	2022-12-07 04:10:01	35
1052	\N	\N	2	3	2022-12-07 13:10:31	2022-12-07 13:10:34	1670389834AVGv.mp3	\N		1	2022-12-07 05:20:02	2022-12-07 05:20:02	35
1053	\N	\N	2	7	2022-12-07 13:11:05	2022-12-07 13:11:12	1670389872aIzK.mp3	\N		1	2022-12-07 05:20:02	2022-12-07 05:20:02	35
1054	\N	\N	2	3	2022-12-07 13:11:20	2022-12-07 13:11:23	1670389884xO03.mp3	\N		1	2022-12-07 05:20:02	2022-12-07 05:20:02	35
1055	\N	\N	2	3	2022-12-07 13:11:32	2022-12-07 13:11:35	1670389895Eu6R.mp3	\N		1	2022-12-07 05:20:02	2022-12-07 05:20:02	35
1056	\N	\N	2	9	2022-12-07 13:11:52	2022-12-07 13:12:01	1670389922Jqfy.mp3	\N		1	2022-12-07 05:20:02	2022-12-07 05:20:02	35
1057	\N	\N	2	9	2022-12-07 13:12:09	2022-12-07 13:12:18	1670389939lrEa.mp3	\N		1	2022-12-07 05:20:02	2022-12-07 05:20:02	35
1058	\N	\N	2	3	2022-12-07 14:12:29	2022-12-07 14:12:32	1670393553wLKh.mp3	\N		1	2022-12-07 06:20:02	2022-12-07 06:20:02	35
1059	\N	\N	2	2	2022-12-07 14:12:33	2022-12-07 14:12:35	16703935552zaf.mp3	\N		1	2022-12-07 06:20:02	2022-12-07 06:20:02	35
1060	\N	\N	2	6	2022-12-07 14:12:40	2022-12-07 14:12:46	1670393566SDDZ.mp3	\N		1	2022-12-07 06:20:02	2022-12-07 06:20:02	35
1061	\N	\N	2	6	2022-12-07 14:12:47	2022-12-07 14:12:53	1670393573lx84.mp3	\N		1	2022-12-07 06:20:02	2022-12-07 06:20:02	35
1062	\N	\N	2	6	2022-12-07 14:41:51	2022-12-07 14:41:57	1670395318fn3L.mp3	\N		1	2022-12-07 06:50:02	2022-12-07 06:50:02	35
1063	\N	\N	2	3	2022-12-07 14:41:58	2022-12-07 14:42:01	16703953219H0O.mp3	\N		1	2022-12-07 06:50:02	2022-12-07 06:50:02	35
1064	\N	\N	2	3	2022-12-08 09:28:03	2022-12-08 09:28:06	1670462886ZW7G.mp3	\N		1	2022-12-08 01:30:02	2022-12-08 01:30:02	35
1065	\N	\N	2	3	2022-12-08 09:28:19	2022-12-08 09:28:22	1670462903sfvj.mp3	\N		1	2022-12-08 01:30:02	2022-12-08 01:30:02	35
1066	\N	\N	2	\N	2022-12-08 09:28:37	2022-12-08 09:28:37	1670462918Mrxb.mp3	\N		1	2022-12-08 01:30:02	2022-12-08 01:30:02	35
1067	\N	\N	2	1	2022-12-08 09:30:28	2022-12-08 09:30:29	1670463030KhjC.mp3	\N		1	2022-12-08 01:40:01	2022-12-08 01:40:01	35
1068	\N	\N	2	\N	2022-12-08 09:32:51	2022-12-08 09:32:51	1670463172LpUH.mp3	\N		1	2022-12-08 01:40:01	2022-12-08 01:40:01	35
1069	\N	\N	2	3	2022-12-08 09:33:12	2022-12-08 09:33:15	1670463196WwuM.mp3	\N		1	2022-12-08 01:40:01	2022-12-08 01:40:01	35
1070	\N	\N	2	1	2022-12-08 09:33:45	2022-12-08 09:33:46	16704632263E59.mp3	\N		1	2022-12-08 01:40:01	2022-12-08 01:40:01	35
1071	\N	\N	2	1	2022-12-08 09:34:11	2022-12-08 09:34:12	1670463253JBcy.mp3	\N		1	2022-12-08 01:40:01	2022-12-08 01:40:01	35
1072	\N	\N	2	2	2022-12-08 09:34:27	2022-12-08 09:34:29	1670463269yDCV.mp3	\N		1	2022-12-08 01:40:01	2022-12-08 01:40:01	35
1073	\N	\N	2	\N	2022-12-08 09:49:56	2022-12-08 09:49:56	1670464197CY39.mp3	\N		1	2022-12-08 01:50:02	2022-12-08 01:50:02	35
1074	\N	\N	2	25	2022-12-08 09:50:04	2022-12-08 09:50:29	16704642301adt.mp3	\N		1	2022-12-08 02:00:02	2022-12-08 02:00:02	35
1075	\N	\N	2	22	2022-12-08 09:54:10	2022-12-08 09:54:32	1670464472530u.mp3	\N		1	2022-12-08 02:00:02	2022-12-08 02:00:02	35
1076	\N	\N	2	23	2022-12-08 09:54:56	2022-12-08 09:55:19	1670464519QdSG.mp3	\N		1	2022-12-08 02:00:02	2022-12-08 02:00:02	35
1077	\N	\N	2	24	2022-12-08 09:57:58	2022-12-08 09:58:22	1670464702pIBm.mp3	\N		1	2022-12-08 02:00:02	2022-12-08 02:00:02	35
1078	\N	\N	2	29	2022-12-08 09:58:27	2022-12-08 09:58:56	1670464738mNP7.mp3	\N		1	2022-12-08 02:00:02	2022-12-08 02:00:02	35
1079	\N	\N	2	5	2022-12-08 10:00:23	2022-12-08 10:00:28	16704648290Hlg.mp3	\N		1	2022-12-08 02:10:01	2022-12-08 02:10:01	35
1080	\N	\N	2	5	2022-12-08 10:00:33	2022-12-08 10:00:38	1670464839XDZt.mp3	\N		1	2022-12-08 02:10:01	2022-12-08 02:10:01	35
1081	\N	\N	2	5	2022-12-08 10:02:28	2022-12-08 10:02:33	16704649547KrG.mp3	\N		1	2022-12-08 02:10:01	2022-12-08 02:10:01	35
1082	\N	\N	2	3	2022-12-08 10:02:41	2022-12-08 10:02:44	1670464964EmoY.mp3	\N		1	2022-12-08 02:10:01	2022-12-08 02:10:01	35
1083	\N	\N	2	1	2022-12-08 10:03:04	2022-12-08 10:03:05	167046498543nt.mp3	\N		1	2022-12-08 02:10:01	2022-12-08 02:10:01	35
1084	\N	\N	2	\N	2022-12-08 10:03:05	2022-12-08 10:03:05	1670464986mo94.mp3	\N		1	2022-12-08 02:10:01	2022-12-08 02:10:01	35
1085	\N	\N	2	2	2022-12-08 10:03:10	2022-12-08 10:03:12	1670464993p0Ts.mp3	\N		1	2022-12-08 02:10:01	2022-12-08 02:10:01	35
1086	\N	\N	2	2	2022-12-08 10:03:17	2022-12-08 10:03:19	1670465000b0qA.mp3	\N		1	2022-12-08 02:10:01	2022-12-08 02:10:01	35
1087	\N	\N	2	20	2022-12-08 10:05:01	2022-12-08 10:05:21	16704651227K6s.mp3	\N		1	2022-12-08 02:10:01	2022-12-08 02:10:01	35
1088	\N	\N	2	6	2022-12-08 10:05:19	2022-12-08 10:05:25	1670465126i1zX.mp3	\N		1	2022-12-08 02:10:01	2022-12-08 02:10:01	35
1089	\N	\N	2	1	2022-12-08 10:10:04	2022-12-08 10:10:05	1670465405i1Ei.mp3	\N		1	2022-12-08 02:20:02	2022-12-08 02:20:02	35
1090	\N	\N	2	4	2022-12-08 10:10:46	2022-12-08 10:10:50	16704654506Vfa.mp3	\N		1	2022-12-08 02:20:02	2022-12-08 02:20:02	35
1091	\N	\N	2	4	2022-12-08 10:10:52	2022-12-08 10:10:56	1670465457ABic.mp3	\N		1	2022-12-08 02:20:02	2022-12-08 02:20:02	35
1092	\N	\N	2	5	2022-12-08 10:11:25	2022-12-08 10:11:30	1670465490UmLc.mp3	\N		1	2022-12-08 02:20:02	2022-12-08 02:20:02	35
1093	\N	\N	2	1	2022-12-08 10:11:31	2022-12-08 10:11:32	1670465492VhG8.mp3	\N		1	2022-12-08 02:20:02	2022-12-08 02:20:02	35
1094	\N	\N	2	4	2022-12-08 10:12:10	2022-12-08 10:12:14	1670465534RNeD.mp3	\N		1	2022-12-08 02:20:02	2022-12-08 02:20:02	35
1095	\N	\N	2	8	2022-12-08 10:12:59	2022-12-08 10:13:07	1670465587wWU6.mp3	\N		1	2022-12-08 02:20:02	2022-12-08 02:20:02	35
1096	\N	\N	2	3	2022-12-08 10:13:27	2022-12-08 10:13:30	1670465610ZHGt.mp3	\N		1	2022-12-08 02:20:02	2022-12-08 02:20:02	35
1097	\N	\N	2	3	2022-12-08 10:13:58	2022-12-08 10:14:01	1670465641zHcz.mp3	\N		1	2022-12-08 02:20:02	2022-12-08 02:20:02	35
1098	\N	\N	2	\N	2022-12-08 10:14:02	2022-12-08 10:14:02	1670465642n4dN.mp3	\N		1	2022-12-08 02:20:02	2022-12-08 02:20:02	35
1099	\N	\N	2	1	2022-12-08 10:14:20	2022-12-08 10:14:21	16704656617f0f.mp3	\N		1	2022-12-08 02:20:02	2022-12-08 02:20:02	35
1100	\N	\N	2	3	2022-12-08 10:15:10	2022-12-08 10:15:13	1670465713YtOy.mp3	\N		1	2022-12-08 02:20:02	2022-12-08 02:20:02	35
1101	\N	\N	2	5	2022-12-08 10:18:04	2022-12-08 10:18:09	1670465890FkzP.mp3	\N		1	2022-12-08 02:20:02	2022-12-08 02:20:02	35
1102	\N	\N	2	3	2022-12-08 10:18:23	2022-12-08 10:18:26	1670465907LnOq.mp3	\N		1	2022-12-08 02:20:02	2022-12-08 02:20:02	35
1103	\N	\N	2	7	2022-12-08 10:18:41	2022-12-08 10:18:48	1670465929aPu7.mp3	\N		1	2022-12-08 02:20:02	2022-12-08 02:20:02	35
1104	\N	\N	2	\N	2022-12-08 10:18:58	2022-12-08 10:18:58	1670465939CR8x.mp3	\N		1	2022-12-08 02:20:02	2022-12-08 02:20:02	35
1105	\N	\N	2	1	2022-12-08 10:19:21	2022-12-08 10:19:22	1670465963V55x.mp3	\N		1	2022-12-08 02:20:02	2022-12-08 02:20:02	35
1106	\N	\N	2	22	2022-12-08 10:21:20	2022-12-08 10:21:42	1670466102AaRw.mp3	\N		1	2022-12-08 02:30:01	2022-12-08 02:30:01	35
1107	\N	\N	2	2	2022-12-08 10:27:56	2022-12-08 10:27:58	1670466478gA5y.mp3	\N		1	2022-12-08 02:30:01	2022-12-08 02:30:01	35
1108	\N	\N	2	7	2022-12-08 10:28:09	2022-12-08 10:28:16	1670466497qbHS.mp3	\N		1	2022-12-08 02:30:01	2022-12-08 02:30:01	35
1109	\N	\N	2	1	2022-12-08 10:31:13	2022-12-08 10:31:14	1670466674cV8Y.mp3	\N		1	2022-12-08 02:40:02	2022-12-08 02:40:02	35
1110	\N	\N	2	1	2022-12-08 10:31:16	2022-12-08 10:31:17	1670466677r0j9.mp3	\N		1	2022-12-08 02:40:02	2022-12-08 02:40:02	35
1111	\N	\N	2	5	2022-12-08 10:31:31	2022-12-08 10:31:36	1670466696DFIr.mp3	\N		1	2022-12-08 02:40:02	2022-12-08 02:40:02	35
1112	\N	\N	2	3	2022-12-08 10:31:38	2022-12-08 10:31:41	1670466701JsJw.mp3	\N		1	2022-12-08 02:40:02	2022-12-08 02:40:02	35
1113	\N	\N	2	11	2022-12-08 10:31:32	2022-12-08 10:31:43	1670466704PiUo.mp3	\N		1	2022-12-08 02:40:02	2022-12-08 02:40:02	35
1114	\N	\N	2	3	2022-12-08 10:33:16	2022-12-08 10:33:19	1670466799GoAR.mp3	\N		1	2022-12-08 02:40:02	2022-12-08 02:40:02	35
1115	\N	\N	2	1	2022-12-08 10:33:38	2022-12-08 10:33:39	1670466819Vite.mp3	\N		1	2022-12-08 02:40:02	2022-12-08 02:40:02	35
1116	\N	\N	2	2	2022-12-08 10:33:51	2022-12-08 10:33:53	16704668336dnb.mp3	\N		1	2022-12-08 02:40:02	2022-12-08 02:40:02	35
1117	\N	\N	2	2	2022-12-08 10:34:09	2022-12-08 10:34:11	167046685164D9.mp3	\N		1	2022-12-08 02:40:02	2022-12-08 02:40:02	35
1118	\N	\N	2	2	2022-12-08 10:35:07	2022-12-08 10:35:09	1670466910AdEY.mp3	\N		1	2022-12-08 02:40:02	2022-12-08 02:40:02	35
1119	\N	\N	2	2	2022-12-08 10:35:27	2022-12-08 10:35:29	1670466930FSIn.mp3	\N		1	2022-12-08 02:40:02	2022-12-08 02:40:02	35
1120	\N	\N	2	1	2022-12-08 10:35:29	2022-12-08 10:35:30	1670466931HIi7.mp3	\N		1	2022-12-08 02:40:02	2022-12-08 02:40:02	35
1121	\N	\N	2	1	2022-12-08 10:35:33	2022-12-08 10:35:34	1670466935rdR9.mp3	\N		1	2022-12-08 02:40:02	2022-12-08 02:40:02	35
1122	\N	\N	2	1	2022-12-08 10:35:36	2022-12-08 10:35:37	1670466938pgih.mp3	\N		1	2022-12-08 02:40:02	2022-12-08 02:40:02	35
1123	\N	\N	2	5	2022-12-08 10:37:15	2022-12-08 10:37:20	1670467041iVEv.mp3	\N		1	2022-12-08 02:40:02	2022-12-08 02:40:02	35
1124	\N	\N	2	5	2022-12-08 10:40:15	2022-12-08 10:40:20	1670467221mVX4.mp3	\N		1	2022-12-08 02:50:01	2022-12-08 02:50:01	35
1125	\N	\N	2	\N	2022-12-08 10:40:22	2022-12-08 10:40:22	1670467223pLoR.mp3	\N		1	2022-12-08 02:50:01	2022-12-08 02:50:01	35
1126	\N	\N	2	17	2022-12-08 10:40:22	2022-12-08 10:40:39	16704672403xLF.mp3	\N		1	2022-12-08 02:50:01	2022-12-08 02:50:01	35
1127	\N	\N	2	7	2022-12-08 10:40:41	2022-12-08 10:40:48	1670467249kEPd.mp3	\N		1	2022-12-08 02:50:01	2022-12-08 02:50:01	35
1128	\N	\N	2	1	2022-12-08 10:40:49	2022-12-08 10:40:50	1670467251MuA5.mp3	\N		1	2022-12-08 02:50:01	2022-12-08 02:50:01	35
1129	\N	\N	2	12	2022-12-08 10:41:33	2022-12-08 10:41:45	16704673061Eve.mp3	\N		1	2022-12-08 02:50:01	2022-12-08 02:50:01	35
1130	\N	\N	2	\N	2022-12-08 10:41:47	2022-12-08 10:41:47	1670467308HJLs.mp3	\N		1	2022-12-08 02:50:01	2022-12-08 02:50:01	35
1131	\N	\N	2	16	2022-12-08 10:41:47	2022-12-08 10:42:03	1670467323ezWW.mp3	\N		1	2022-12-08 02:50:01	2022-12-08 02:50:01	35
1132	\N	\N	2	1	2022-12-08 10:42:20	2022-12-08 10:42:21	1670467341KJGv.mp3	\N		1	2022-12-08 02:50:01	2022-12-08 02:50:01	35
1133	\N	\N	2	\N	2022-12-08 10:42:21	2022-12-08 10:42:21	16704673426JXG.mp3	\N		1	2022-12-08 02:50:01	2022-12-08 02:50:01	35
1134	\N	\N	2	16	2022-12-08 10:42:47	2022-12-08 10:43:03	1670467383uSMi.mp3	\N		1	2022-12-08 02:50:01	2022-12-08 02:50:01	35
1135	\N	\N	2	1	2022-12-08 10:43:24	2022-12-08 10:43:25	1670467405hqs4.mp3	\N		1	2022-12-08 02:50:01	2022-12-08 02:50:01	35
1136	\N	\N	2	\N	2022-12-08 10:43:24	2022-12-08 10:43:24	1670467405Sw3e.mp3	\N		1	2022-12-08 02:50:01	2022-12-08 02:50:01	35
1137	\N	\N	2	9	2022-12-08 10:43:41	2022-12-08 10:43:50	1670467431M62D.mp3	\N		1	2022-12-08 02:50:01	2022-12-08 02:50:01	35
1138	\N	\N	2	10	2022-12-08 10:44:13	2022-12-08 10:44:23	1670467464Y035.mp3	\N		1	2022-12-08 02:50:01	2022-12-08 02:50:01	35
1139	\N	\N	2	6	2022-12-08 10:44:32	2022-12-08 10:44:38	16704674798v0O.mp3	\N		1	2022-12-08 02:50:01	2022-12-08 02:50:01	35
1140	\N	\N	2	7	2022-12-08 10:44:45	2022-12-08 10:44:52	1670467492c4cz.mp3	\N		1	2022-12-08 02:50:01	2022-12-08 02:50:01	35
1141	\N	\N	2	3	2022-12-08 11:02:04	2022-12-08 11:02:07	16704685274AHF.mp3	\N		1	2022-12-08 03:10:02	2022-12-08 03:10:02	35
1142	\N	\N	2	3	2022-12-08 11:02:15	2022-12-08 11:02:18	1670468539UBch.mp3	\N		1	2022-12-08 03:10:02	2022-12-08 03:10:02	35
1143	\N	\N	2	7	2022-12-08 11:02:43	2022-12-08 11:02:50	1670468570MIHm.mp3	\N		1	2022-12-08 03:10:02	2022-12-08 03:10:02	35
1144	\N	\N	2	6	2022-12-08 11:03:19	2022-12-08 11:03:25	1670468605GFGp.mp3	\N		1	2022-12-08 03:10:02	2022-12-08 03:10:02	35
1145	\N	\N	2	2	2022-12-08 11:03:37	2022-12-08 11:03:39	1670468620BZxE.mp3	\N		1	2022-12-08 03:10:02	2022-12-08 03:10:02	35
1146	\N	\N	2	1	2022-12-08 11:03:46	2022-12-08 11:03:47	1670468628SxgQ.mp3	\N		1	2022-12-08 03:10:02	2022-12-08 03:10:02	35
1147	\N	\N	2	\N	2022-12-08 11:04:41	2022-12-08 11:04:41	167046868172Sx.mp3	\N		1	2022-12-08 03:10:02	2022-12-08 03:10:02	35
1148	\N	\N	2	4	2022-12-08 11:05:28	2022-12-08 11:05:32	1670468733oJr4.mp3	\N		1	2022-12-08 03:10:02	2022-12-08 03:10:02	35
1149	\N	\N	2	4	2022-12-08 11:06:11	2022-12-08 11:06:15	1670468776Qp1g.mp3	\N		1	2022-12-08 03:10:02	2022-12-08 03:10:02	35
1150	\N	\N	2	2	2022-12-08 11:06:36	2022-12-08 11:06:38	1670468798XYU1.mp3	\N		1	2022-12-08 03:10:02	2022-12-08 03:10:02	35
1151	\N	\N	2	2	2022-12-08 11:06:53	2022-12-08 11:06:55	1670468815PjXE.mp3	\N		1	2022-12-08 03:10:02	2022-12-08 03:10:02	35
1152	\N	\N	2	4	2022-12-08 11:07:10	2022-12-08 11:07:14	1670468834Pk1V.mp3	\N		1	2022-12-08 03:10:02	2022-12-08 03:10:02	35
1153	\N	\N	2	2	2022-12-08 11:07:33	2022-12-08 11:07:35	1670468855gzX4.mp3	\N		1	2022-12-08 03:10:02	2022-12-08 03:10:02	35
1154	\N	\N	2	5	2022-12-08 11:08:13	2022-12-08 11:08:18	1670468898x3z3.mp3	\N		1	2022-12-08 03:10:02	2022-12-08 03:10:02	35
1155	\N	\N	2	2	2022-12-08 11:18:22	2022-12-08 11:18:24	167046950596MK.mp3	\N		1	2022-12-08 03:20:02	2022-12-08 03:20:02	35
1156	\N	\N	2	2	2022-12-08 11:21:47	2022-12-08 11:21:49	1670469709Ro2u.mp3	\N		1	2022-12-08 03:30:02	2022-12-08 03:30:02	35
1157	\N	\N	2	2	2022-12-08 11:23:35	2022-12-08 11:23:37	1670469818PM03.mp3	\N		1	2022-12-08 03:30:02	2022-12-08 03:30:02	35
1158	\N	\N	2	1	2022-12-08 11:23:52	2022-12-08 11:23:53	1670469833omQ5.mp3	\N		1	2022-12-08 03:30:02	2022-12-08 03:30:02	35
1159	\N	\N	2	7	2022-12-08 11:24:06	2022-12-08 11:24:13	1670469853jpV8.mp3	\N		1	2022-12-08 03:30:02	2022-12-08 03:30:02	35
1160	\N	\N	2	3	2022-12-08 11:24:19	2022-12-08 11:24:22	16704698624Kxc.mp3	\N		1	2022-12-08 03:30:02	2022-12-08 03:30:02	35
1161	\N	\N	2	6	2022-12-08 11:24:33	2022-12-08 11:24:39	1670469880XBz2.mp3	\N		1	2022-12-08 03:30:02	2022-12-08 03:30:02	35
1162	\N	\N	2	1	2022-12-08 11:24:46	2022-12-08 11:24:47	1670469887mm2Y.mp3	\N		1	2022-12-08 03:30:02	2022-12-08 03:30:02	35
1163	\N	\N	2	4	2022-12-08 11:25:00	2022-12-08 11:25:04	1670469904OrUw.mp3	\N		1	2022-12-08 03:30:02	2022-12-08 03:30:02	35
1164	\N	\N	2	27	2022-12-08 11:26:19	2022-12-08 11:26:46	1670470006pDSw.mp3	\N		1	2022-12-08 03:30:02	2022-12-08 03:30:02	35
1165	\N	\N	2	2	2022-12-08 11:30:32	2022-12-08 11:30:34	1670470235VtMg.mp3	\N		1	2022-12-08 03:40:01	2022-12-08 03:40:01	35
1166	\N	\N	2	3	2022-12-08 11:30:49	2022-12-08 11:30:52	1670470253O6Zi.mp3	\N		1	2022-12-08 03:40:01	2022-12-08 03:40:01	35
1167	\N	\N	2	2	2022-12-08 11:31:06	2022-12-08 11:31:08	1670470268VoT3.mp3	\N		1	2022-12-08 03:40:01	2022-12-08 03:40:01	35
1168	\N	\N	2	1	2022-12-08 11:31:15	2022-12-08 11:31:16	1670470277chT3.mp3	\N		1	2022-12-08 03:40:01	2022-12-08 03:40:01	35
1169	\N	\N	2	3	2022-12-08 11:31:17	2022-12-08 11:31:20	16704702817lP2.mp3	\N		1	2022-12-08 03:40:01	2022-12-08 03:40:01	35
1170	\N	\N	2	1	2022-12-08 11:31:33	2022-12-08 11:31:34	1670470294rS7N.mp3	\N		1	2022-12-08 03:40:01	2022-12-08 03:40:01	35
1171	\N	\N	2	17	2022-12-08 11:41:05	2022-12-08 11:41:22	1670470883hz9p.mp3	\N		1	2022-12-08 03:50:01	2022-12-08 03:50:01	35
1172	\N	\N	2	3	2022-12-08 14:17:57	2022-12-08 14:18:00	167048028141YP.mp3	\N		1	2022-12-08 06:20:02	2022-12-08 06:20:02	35
1173	\N	\N	2	3	2022-12-08 14:18:04	2022-12-08 14:18:07	1670480288oFuI.mp3	\N		1	2022-12-08 06:20:02	2022-12-08 06:20:02	35
1174	\N	\N	2	3	2022-12-08 14:18:10	2022-12-08 14:18:13	1670480294bt9N.mp3	\N		1	2022-12-08 06:20:02	2022-12-08 06:20:02	35
1175	\N	\N	2	4	2022-12-08 14:18:16	2022-12-08 14:18:20	1670480301W54S.mp3	\N		1	2022-12-08 06:20:02	2022-12-08 06:20:02	35
1176	\N	\N	2	\N	2022-12-08 14:18:25	2022-12-08 14:18:25	1670480306QMNm.mp3	\N		1	2022-12-08 06:20:02	2022-12-08 06:20:02	35
1177	\N	\N	2	2	2022-12-08 14:18:29	2022-12-08 14:18:31	1670480311VE4V.mp3	\N		1	2022-12-08 06:20:02	2022-12-08 06:20:02	35
1178	\N	\N	2	1	2022-12-08 14:19:35	2022-12-08 14:19:36	16704803766TUf.mp3	\N		1	2022-12-08 06:20:02	2022-12-08 06:20:02	35
1179	\N	\N	2	\N	2022-12-08 14:19:36	2022-12-08 14:19:36	16704803772Vwy.mp3	\N		1	2022-12-08 06:20:02	2022-12-08 06:20:02	35
1180	\N	\N	2	\N	2022-12-08 14:20:59	2022-12-08 14:20:59	16704804606CMB.mp3	\N		1	2022-12-08 06:30:01	2022-12-08 06:30:01	35
1181	\N	\N	2	\N	2022-12-08 14:21:00	2022-12-08 14:21:00	1670480461WImJ.mp3	\N		1	2022-12-08 06:30:01	2022-12-08 06:30:01	35
1182	\N	\N	2	\N	2022-12-08 14:49:05	2022-12-08 14:49:05	1670482145m5b9.mp3	\N		1	2022-12-08 06:50:02	2022-12-08 06:50:02	35
1183	\N	\N	2	\N	2022-12-08 14:49:22	2022-12-08 14:49:22	1670482162e2rP.mp3	\N		1	2022-12-08 06:50:02	2022-12-08 06:50:02	35
1184	\N	\N	2	3	2022-12-08 14:49:28	2022-12-08 14:49:31	1670482172og6I.mp3	\N		1	2022-12-08 06:50:02	2022-12-08 06:50:02	35
1185	\N	\N	2	2	2022-12-08 14:49:41	2022-12-08 14:49:43	1670482183KaL8.mp3	\N		1	2022-12-08 06:50:02	2022-12-08 06:50:02	35
1186	\N	\N	2	3	2022-12-08 14:49:45	2022-12-08 14:49:48	1670482188JYSH.mp3	\N		1	2022-12-08 06:50:02	2022-12-08 06:50:02	35
1187	\N	\N	2	1	2022-12-08 14:49:50	2022-12-08 14:49:51	1670482191GlgQ.mp3	\N		1	2022-12-08 06:50:02	2022-12-08 06:50:02	35
1188	\N	\N	2	3	2022-12-08 14:49:56	2022-12-08 14:49:59	1670482199L89n.mp3	\N		1	2022-12-08 06:50:02	2022-12-08 06:50:02	35
1189	\N	\N	2	6	2022-12-08 14:50:02	2022-12-08 14:50:08	16704822089ZEp.mp3	\N		1	2022-12-08 07:00:01	2022-12-08 07:00:01	35
1190	\N	\N	2	\N	2022-12-08 15:00:44	2022-12-08 15:00:44	167048284453e9.mp3	\N		1	2022-12-08 07:10:01	2022-12-08 07:10:01	35
1191	\N	\N	2	2	2022-12-08 15:01:00	2022-12-08 15:01:02	1670482863IxhC.mp3	\N		1	2022-12-08 07:10:01	2022-12-08 07:10:01	35
1192	\N	\N	2	\N	2022-12-08 15:02:18	2022-12-08 15:02:18	16704829391yu1.mp3	\N		1	2022-12-08 07:10:01	2022-12-08 07:10:01	35
1193	\N	\N	2	2	2022-12-08 15:02:31	2022-12-08 15:02:33	1670482954CHlu.mp3	\N		1	2022-12-08 07:10:01	2022-12-08 07:10:01	35
1194	\N	\N	2	2	2022-12-08 15:02:36	2022-12-08 15:02:38	1670482958EZDk.mp3	\N		1	2022-12-08 07:10:01	2022-12-08 07:10:01	35
1195	\N	\N	2	2	2022-12-08 15:02:42	2022-12-08 15:02:44	167048296570S2.mp3	\N		1	2022-12-08 07:10:01	2022-12-08 07:10:01	35
1196	\N	\N	2	3	2022-12-08 15:02:50	2022-12-08 15:02:53	1670482974ClQq.mp3	\N		1	2022-12-08 07:10:01	2022-12-08 07:10:01	35
1197	\N	\N	2	16	2022-12-08 15:03:02	2022-12-08 15:03:18	1670482999unGG.mp3	\N		1	2022-12-08 07:10:01	2022-12-08 07:10:01	35
1198	\N	\N	2	\N	2022-12-08 15:06:33	2022-12-08 15:06:33	1670483194zPzC.mp3	\N		1	2022-12-08 07:10:01	2022-12-08 07:10:01	35
1199	\N	\N	2	\N	2022-12-08 15:06:37	2022-12-08 15:06:37	1670483198QjKW.mp3	\N		1	2022-12-08 07:10:01	2022-12-08 07:10:01	35
1200	\N	\N	2	\N	2022-12-08 15:06:44	2022-12-08 15:06:44	1670483204P8zu.mp3	\N		1	2022-12-08 07:10:01	2022-12-08 07:10:01	35
1201	\N	\N	2	16	2022-12-08 15:08:03	2022-12-08 15:08:19	1670483299iCSW.mp3	\N		1	2022-12-08 07:10:01	2022-12-08 07:10:01	35
1202	\N	\N	2	6	2022-12-08 15:09:27	2022-12-08 15:09:33	1670483374Ya5a.mp3	\N		1	2022-12-08 07:10:01	2022-12-08 07:10:01	35
1203	\N	\N	2	26	2022-12-08 15:11:14	2022-12-08 15:11:40	1670483501y7zn.mp3	\N		1	2022-12-08 07:20:02	2022-12-08 07:20:02	35
1204	\N	\N	2	1	2022-12-08 15:12:28	2022-12-08 15:12:29	1670483550ETnz.mp3	\N		1	2022-12-08 07:20:02	2022-12-08 07:20:02	35
1205	\N	\N	2	8	2022-12-08 15:16:26	2022-12-08 15:16:34	1670483795a0T5.mp3	\N		1	2022-12-08 07:20:02	2022-12-08 07:20:02	35
1206	\N	\N	2	2	2022-12-08 15:16:36	2022-12-08 15:16:38	16704837992DRl.mp3	\N		1	2022-12-08 07:20:02	2022-12-08 07:20:02	35
1207	\N	\N	2	5	2022-12-08 15:16:53	2022-12-08 15:16:58	1670483819Bn6u.mp3	\N		1	2022-12-08 07:20:02	2022-12-08 07:20:02	35
1208	\N	\N	2	14	2022-12-08 15:29:09	2022-12-08 15:29:23	1670484563rd0D.mp3	\N		1	2022-12-08 07:30:01	2022-12-08 07:30:01	35
1209	\N	\N	2	6	2022-12-08 15:30:06	2022-12-08 15:30:12	1670484612R25t.mp3	\N		1	2022-12-08 07:40:02	2022-12-08 07:40:02	35
1210	\N	\N	2	5	2022-12-08 15:31:44	2022-12-08 15:31:49	167048471092y6.mp3	\N		1	2022-12-08 07:40:02	2022-12-08 07:40:02	35
1211	\N	\N	2	4	2022-12-08 15:32:02	2022-12-08 15:32:06	1670484727wvwS.mp3	\N		1	2022-12-08 07:40:02	2022-12-08 07:40:02	35
1212	\N	\N	2	3	2022-12-08 15:32:14	2022-12-08 15:32:17	1670484738SO38.mp3	\N		1	2022-12-08 07:40:02	2022-12-08 07:40:02	35
1213	\N	\N	2	2	2022-12-08 15:33:09	2022-12-08 15:33:11	16704847920OmD.mp3	\N		1	2022-12-08 07:40:02	2022-12-08 07:40:02	35
1214	\N	\N	2	21	2022-12-09 09:16:25	2022-12-09 09:16:46	16705486078b7l.mp3	\N		1	2022-12-09 01:20:02	2022-12-09 01:20:02	35
1215	\N	\N	2	\N	2022-12-09 09:17:12	2022-12-09 09:17:12	1670548633oFQ4.mp3	\N		1	2022-12-09 01:20:02	2022-12-09 01:20:02	35
1216	\N	\N	2	20	2022-12-09 09:17:13	2022-12-09 09:17:33	1670548654kEvC.mp3	\N		1	2022-12-09 01:20:02	2022-12-09 01:20:02	35
1217	\N	\N	2	20	2022-12-09 09:31:02	2022-12-09 09:31:22	1670549482mT1m.mp3	\N		1	2022-12-09 01:40:01	2022-12-09 01:40:01	35
1218	\N	\N	2	21	2022-12-09 09:39:21	2022-12-09 09:39:42	1670549983X3LK.mp3	\N		1	2022-12-09 01:40:01	2022-12-09 01:40:01	35
1219	\N	\N	2	16	2022-12-09 09:44:00	2022-12-09 09:44:16	1670550256BZtJ.mp3	\N		1	2022-12-09 01:50:02	2022-12-09 01:50:02	35
1220	\N	\N	2	2	2022-12-09 09:55:51	2022-12-09 09:55:53	1670550954cxkE.mp3	\N		1	2022-12-09 02:00:01	2022-12-09 02:00:01	35
1221	\N	\N	2	\N	2022-12-09 09:55:59	2022-12-09 09:55:59	1670550960LsHY.mp3	\N		1	2022-12-09 02:00:01	2022-12-09 02:00:01	35
1222	\N	\N	2	1	2022-12-09 09:56:05	2022-12-09 09:56:06	1670550967eUoy.mp3	\N		1	2022-12-09 02:00:01	2022-12-09 02:00:01	35
1223	\N	\N	2	\N	2022-12-09 09:56:12	2022-12-09 09:56:12	1670550973mIKo.mp3	\N		1	2022-12-09 02:00:01	2022-12-09 02:00:01	35
1224	\N	\N	2	\N	2022-12-09 09:56:12	2022-12-09 09:56:12	1670550974PmIv.mp3	\N		1	2022-12-09 02:00:01	2022-12-09 02:00:01	35
1225	\N	\N	2	3	2022-12-09 09:56:17	2022-12-09 09:56:20	1670550981CNqN.mp3	\N		1	2022-12-09 02:00:01	2022-12-09 02:00:01	35
1226	\N	\N	2	1	2022-12-09 09:56:27	2022-12-09 09:56:28	1670550989gxSw.mp3	\N		1	2022-12-09 02:00:01	2022-12-09 02:00:01	35
1227	\N	\N	2	12	2022-12-09 09:56:28	2022-12-09 09:56:40	1670551001ovne.mp3	\N		1	2022-12-09 02:00:01	2022-12-09 02:00:01	35
1228	\N	\N	2	\N	2022-12-09 09:56:46	2022-12-09 09:56:46	16705510077Vhv.mp3	\N		1	2022-12-09 02:00:01	2022-12-09 02:00:01	35
1229	\N	\N	2	1	2022-12-09 09:56:47	2022-12-09 09:56:48	1670551009fFHu.mp3	\N		1	2022-12-09 02:00:01	2022-12-09 02:00:01	35
1230	\N	\N	2	17	2022-12-09 10:09:21	2022-12-09 10:09:38	16705517785cVL.mp3	\N		1	2022-12-09 02:10:01	2022-12-09 02:10:01	35
1231	\N	\N	2	3	2022-12-09 10:30:26	2022-12-09 10:30:29	1670553029oFTG.mp3	\N		1	2022-12-09 02:40:01	2022-12-09 02:40:01	35
1232	\N	\N	2	4	2022-12-09 10:30:33	2022-12-09 10:30:37	1670553038LsGX.mp3	\N		1	2022-12-09 02:40:01	2022-12-09 02:40:01	35
1233	\N	\N	2	4	2022-12-09 10:30:41	2022-12-09 10:30:45	1670553046qVi8.mp3	\N		1	2022-12-09 02:40:01	2022-12-09 02:40:01	35
1234	\N	\N	2	4	2022-12-09 10:31:10	2022-12-09 10:31:14	1670553074dWBs.mp3	\N		1	2022-12-09 02:40:01	2022-12-09 02:40:01	35
1235	\N	\N	2	4	2022-12-09 10:31:19	2022-12-09 10:31:23	1670553083PWKg.mp3	\N		1	2022-12-09 02:40:01	2022-12-09 02:40:01	35
1236	\N	\N	2	\N	2022-12-09 10:31:28	2022-12-09 10:31:28	1670553088XoqQ.mp3	\N		1	2022-12-09 02:40:01	2022-12-09 02:40:01	35
1237	\N	\N	2	\N	2022-12-09 10:31:52	2022-12-09 10:31:52	16705531132Hw1.mp3	\N		1	2022-12-09 02:40:01	2022-12-09 02:40:01	35
1238	\N	\N	2	\N	2022-12-09 10:31:52	2022-12-09 10:31:52	1670553113Z0Z4.mp3	\N		1	2022-12-09 02:40:01	2022-12-09 02:40:01	35
1239	\N	\N	2	6	2022-12-09 10:32:23	2022-12-09 10:32:29	1670553149b1pG.mp3	\N		1	2022-12-09 02:40:01	2022-12-09 02:40:01	35
1240	\N	\N	2	12	2022-12-09 10:32:32	2022-12-09 10:32:44	1670553165A7bA.mp3	\N		1	2022-12-09 02:40:01	2022-12-09 02:40:01	35
1241	\N	\N	2	1	2022-12-09 10:33:33	2022-12-09 10:33:34	1670553215PfEv.mp3	\N		1	2022-12-09 02:40:01	2022-12-09 02:40:01	35
1242	\N	\N	2	16	2022-12-09 10:33:34	2022-12-09 10:33:50	1670553230Uo8w.mp3	\N		1	2022-12-09 02:40:01	2022-12-09 02:40:01	35
1243	\N	\N	2	21	2022-12-09 10:33:57	2022-12-09 10:34:18	1670553259QX8p.mp3	\N		1	2022-12-09 02:40:01	2022-12-09 02:40:01	35
1244	\N	\N	2	5	2022-12-09 11:06:57	2022-12-09 11:07:02	1670555223sL6t.mp3	\N		1	2022-12-09 03:10:02	2022-12-09 03:10:02	35
1245	\N	\N	2	6	2022-12-09 11:10:15	2022-12-09 11:10:21	16705554224A28.mp3	\N		1	2022-12-09 03:20:01	2022-12-09 03:20:01	35
1246	\N	\N	2	2	2022-12-09 11:15:00	2022-12-09 11:15:02	1670555702gmSM.mp3	\N		1	2022-12-09 03:20:01	2022-12-09 03:20:01	35
1247	\N	\N	2	\N	2022-12-09 11:15:12	2022-12-09 11:15:12	16705557128yMn.mp3	\N		1	2022-12-09 03:20:01	2022-12-09 03:20:01	35
1248	\N	\N	2	2	2022-12-09 11:15:12	2022-12-09 11:15:14	16705557145Qtm.mp3	\N		1	2022-12-09 03:20:01	2022-12-09 03:20:01	35
1249	\N	\N	2	4	2022-12-09 11:21:44	2022-12-09 11:21:48	1670556109R5No.mp3	\N		1	2022-12-09 03:30:01	2022-12-09 03:30:01	35
1250	\N	\N	2	12	2022-12-09 11:22:55	2022-12-09 11:23:07	1670556188eQYV.mp3	\N		1	2022-12-09 03:30:01	2022-12-09 03:30:01	35
1251	\N	\N	2	\N	2022-12-09 11:23:13	2022-12-09 11:23:13	1670556193G1HZ.mp3	\N		1	2022-12-09 03:30:01	2022-12-09 03:30:01	35
1252	\N	\N	2	15	2022-12-09 11:23:40	2022-12-09 11:23:55	1670556236r3yl.mp3	\N		1	2022-12-09 03:30:01	2022-12-09 03:30:01	35
1253	\N	\N	2	54	2022-12-09 11:27:28	2022-12-09 11:28:22	1670556503DKVF.mp3	\N		1	2022-12-09 03:30:01	2022-12-09 03:30:01	35
1254	\N	\N	2	2	2022-12-09 11:28:36	2022-12-09 11:28:38	1670556519HdUr.mp3	\N		1	2022-12-09 03:30:01	2022-12-09 03:30:01	35
1255	\N	\N	2	\N	2022-12-09 11:49:47	2022-12-09 11:49:47	1670557788Jebo.mp3	\N		1	2022-12-09 03:50:01	2022-12-09 03:50:01	35
1256	\N	\N	2	1	2022-12-09 11:51:04	2022-12-09 11:51:05	1670557865VOzp.mp3	\N		1	2022-12-09 04:00:02	2022-12-09 04:00:02	35
1257	\N	\N	2	7	2022-12-09 11:51:05	2022-12-09 11:51:12	1670557873qnJf.mp3	\N		1	2022-12-09 04:00:02	2022-12-09 04:00:02	35
1258	\N	\N	2	1	2022-12-09 11:51:22	2022-12-09 11:51:23	1670557883QSlk.mp3	\N		1	2022-12-09 04:00:02	2022-12-09 04:00:02	35
1259	\N	\N	2	1	2022-12-09 11:51:40	2022-12-09 11:51:41	1670557901UtuE.mp3	\N		1	2022-12-09 04:00:02	2022-12-09 04:00:02	35
1260	\N	\N	2	7	2022-12-09 11:51:41	2022-12-09 11:51:48	16705579090iSP.mp3	\N		1	2022-12-09 04:00:02	2022-12-09 04:00:02	35
1261	\N	\N	2	2	2022-12-09 13:06:06	2022-12-09 13:06:08	1670562369DBe6.mp3	\N		1	2022-12-09 05:10:02	2022-12-09 05:10:02	35
1262	\N	\N	2	24	2022-12-09 13:06:10	2022-12-09 13:06:34	1670562395ZtyW.mp3	\N		1	2022-12-09 05:10:02	2022-12-09 05:10:02	35
1263	\N	\N	2	33	2022-12-09 13:06:42	2022-12-09 13:07:15	1670562435xTQp.mp3	\N		1	2022-12-09 05:10:02	2022-12-09 05:10:02	35
1294	\N	\N	2	10	2022-12-21 15:28:39	2022-12-21 15:28:49	1671607730QRLK.mp3	\N		1	2022-12-21 07:30:02	2022-12-21 07:30:02	35
1333	\N	\N	2	18	2023-02-15 17:22:03	2023-02-15 17:22:21	1676452942DXJ7.mp3	\N		1	2023-02-15 09:30:02	2023-02-15 09:30:02	35
1334	\N	\N	2	1	2023-04-12 09:50:07	2023-04-12 09:50:08	1681264205ISki.mp3	\N		1	2023-04-12 02:00:02	2023-04-12 02:00:02	35
1335	\N	\N	2	1	2023-04-12 09:50:37	2023-04-12 09:50:38	1681264235b1jm.mp3	\N		1	2023-04-12 02:00:02	2023-04-12 02:00:02	35
1336	\N	\N	2	2	2023-04-12 09:51:40	2023-04-12 09:51:42	1681264298vQBP.mp3	\N		1	2023-04-12 02:00:02	2023-04-12 02:00:02	35
1337	\N	\N	2	2	2023-04-12 09:51:48	2023-04-12 09:51:50	16812643068oOk.mp3	\N		1	2023-04-12 02:00:02	2023-04-12 02:00:02	35
1338	\N	\N	2	2	2023-04-12 09:52:10	2023-04-12 09:52:12	1681264329teQm.mp3	\N		1	2023-04-12 02:00:02	2023-04-12 02:00:02	35
1339	\N	\N	2	3	2023-04-12 09:52:16	2023-04-12 09:52:19	16812643355eca.mp3	\N		1	2023-04-12 02:00:02	2023-04-12 02:00:02	35
1340	\N	\N	2	1	2023-04-12 09:52:29	2023-04-12 09:52:30	1681264347eufz.mp3	\N		1	2023-04-12 02:00:02	2023-04-12 02:00:02	35
1341	\N	\N	2	\N	2023-04-12 09:53:00	2023-04-12 09:53:00	1681264376myJv.mp3	\N		1	2023-04-12 02:00:02	2023-04-12 02:00:02	35
1342	\N	\N	2	5	2023-04-12 09:53:02	2023-04-12 09:53:07	1681264384ev5V.mp3	\N		1	2023-04-12 02:00:02	2023-04-12 02:00:02	35
1414	\N	\N	2	\N	2023-05-05 16:38:38	2023-05-05 16:38:38	16832759196zhj.mp3	\N		1	2023-05-05 08:40:01	2023-05-05 08:40:01	35
1415	\N	\N	2	233680	2023-05-05 16:38:38	2023-05-08 09:33:18	16835095999gyw.mp3	\N		1	2023-05-08 01:40:01	2023-05-08 01:40:01	35
1416	\N	\N	2	2	2023-05-08 09:37:59	2023-05-08 09:38:01	1683509882tgAY.mp3	\N		1	2023-05-08 01:40:01	2023-05-08 01:40:01	35
1417	\N	\N	2	1	2023-05-08 11:20:04	2023-05-08 11:20:05	1683516005Qjyo.mp3	\N		1	2023-05-08 03:30:01	2023-05-08 03:30:01	35
1418	\N	\N	2	2	2023-05-08 11:20:08	2023-05-08 11:20:10	1683516010gOMo.mp3	\N		1	2023-05-08 03:30:01	2023-05-08 03:30:01	35
1419	\N	\N	2	2	2023-05-08 11:20:13	2023-05-08 11:20:15	1683516015NS18.mp3	\N		1	2023-05-08 03:30:01	2023-05-08 03:30:01	35
1420	\N	\N	2	3	2023-05-08 11:20:19	2023-05-08 11:20:22	1683516022DKm1.mp3	\N		1	2023-05-08 03:30:01	2023-05-08 03:30:01	35
1421	\N	\N	2	1	2023-05-08 11:20:25	2023-05-08 11:20:26	1683516026MvUv.mp3	\N		1	2023-05-08 03:30:01	2023-05-08 03:30:01	35
1422	\N	\N	2	2	2023-05-08 11:21:12	2023-05-08 11:21:14	1683516074RJeZ.mp3	\N		1	2023-05-08 03:30:01	2023-05-08 03:30:01	35
1423	\N	\N	2	2	2023-05-08 11:21:17	2023-05-08 11:21:19	1683516079i4JO.mp3	\N		1	2023-05-08 03:30:01	2023-05-08 03:30:01	35
1424	\N	\N	2	2	2023-05-08 11:21:25	2023-05-08 11:21:27	1683516088KT5d.mp3	\N		1	2023-05-08 03:30:01	2023-05-08 03:30:01	35
1425	\N	\N	2	3	2023-05-08 11:21:35	2023-05-08 11:21:38	1683516099HznR.mp3	\N		1	2023-05-08 03:30:01	2023-05-08 03:30:01	35
1426	\N	\N	2	2	2023-05-08 11:23:21	2023-05-08 11:23:23	1683516203Txe0.mp3	\N		1	2023-05-08 03:30:01	2023-05-08 03:30:01	35
1427	\N	\N	2	2	2023-05-08 11:33:21	2023-05-08 11:33:23	1683516803MxTD.mp3	\N		1	2023-05-08 03:40:02	2023-05-08 03:40:02	35
1428	\N	\N	2	4	2023-05-08 11:41:18	2023-05-08 11:41:22	1683517283pDM1.mp3	\N		1	2023-05-08 03:50:02	2023-05-08 03:50:02	35
1429	\N	\N	2	2	2023-05-08 11:41:23	2023-05-08 11:41:25	1683517286z9Ob.mp3	\N		1	2023-05-08 03:50:02	2023-05-08 03:50:02	35
1430	\N	\N	2	3	2023-05-08 11:41:31	2023-05-08 11:41:34	1683517295N3fs.mp3	\N		1	2023-05-08 03:50:02	2023-05-08 03:50:02	35
1431	\N	\N	2	16	2023-05-08 11:41:47	2023-05-08 11:42:03	1683517323c744.mp3	\N		1	2023-05-08 03:50:02	2023-05-08 03:50:02	35
1432	\N	\N	2	13	2023-05-08 11:43:13	2023-05-08 11:43:26	1683517406fTOM.mp3	\N		1	2023-05-08 03:50:02	2023-05-08 03:50:02	35
1433	\N	\N	2	5	2023-05-08 13:43:21	2023-05-08 13:43:26	1683524607Jtvk.mp3	\N		1	2023-05-08 05:50:01	2023-05-08 05:50:01	35
1434	\N	\N	2	3	2023-05-08 13:43:28	2023-05-08 13:43:31	16835246120aRL.mp3	\N		1	2023-05-08 05:50:01	2023-05-08 05:50:01	35
1435	\N	\N	2	8	2023-05-08 13:43:34	2023-05-08 13:43:42	16835246232VEp.mp3	\N		1	2023-05-08 05:50:01	2023-05-08 05:50:01	35
1436	\N	\N	2	3	2023-05-08 13:46:09	2023-05-08 13:46:12	168352477285vD.mp3	\N		1	2023-05-08 05:50:01	2023-05-08 05:50:01	35
1437	\N	\N	2	4	2023-05-08 13:46:12	2023-05-08 13:46:16	1683524776ab0F.mp3	\N		1	2023-05-08 05:50:01	2023-05-08 05:50:01	35
1438	\N	\N	2	2	2023-05-08 14:20:39	2023-05-08 14:20:41	1683526842USp4.mp3	\N		1	2023-05-08 06:30:01	2023-05-08 06:30:01	35
1439	\N	\N	2	\N	2023-05-08 17:15:57	2023-05-08 17:15:57	1683537357sqZB.mp3	\N		1	2023-05-08 09:20:02	2023-05-08 09:20:02	35
1449	\N	\N	2	11	2023-05-16 14:02:05	2023-05-16 14:02:16	1684216937e6sA.mp3	\N		1	2023-05-16 06:10:05	2023-05-16 06:10:05	35
1450	\N	\N	2	4	2023-05-16 14:12:57	2023-05-16 14:13:01	1684217582dKC6.mp3	\N		1	2023-05-16 06:20:05	2023-05-16 06:20:05	35
1451	\N	\N	2	2	2023-05-16 14:19:38	2023-05-16 14:19:40	1684217981ouLR.mp3	\N		1	2023-05-16 06:20:05	2023-05-16 06:20:05	35
1452	\N	\N	2	14	2023-05-16 14:35:05	2023-05-16 14:35:19	1684218920IXOm.mp3	\N		1	2023-05-16 06:40:04	2023-05-16 06:40:04	35
1453	\N	\N	2	16	2023-05-16 15:50:42	2023-05-16 15:50:58	1684223458akKX.mp3	\N		1	2023-05-16 08:00:05	2023-05-16 08:00:05	35
1454	\N	\N	2	8	2023-05-16 16:10:06	2023-05-16 16:10:14	1684224614lgaI.mp3	\N		1	2023-05-16 08:20:05	2023-05-16 08:20:05	35
1455	\N	\N	2	3	2023-05-16 16:25:09	2023-05-16 16:25:12	1684225513aSzE.mp3	\N		1	2023-05-16 08:30:04	2023-05-16 08:30:04	35
1456	\N	\N	2	3	2023-05-16 16:30:19	2023-05-16 16:30:22	1684225824Pfqs.mp3	\N		1	2023-05-16 08:40:04	2023-05-16 08:40:04	35
1457	\N	\N	2	3	2023-05-16 16:36:05	2023-05-16 16:36:08	1684226168X9hp.mp3	\N		1	2023-05-16 08:40:04	2023-05-16 08:40:04	35
1458	\N	\N	2	1	2023-05-16 16:38:24	2023-05-16 16:38:25	1684226305LdyG.mp3	\N		1	2023-05-16 08:40:04	2023-05-16 08:40:04	35
1459	\N	\N	2	4	2023-05-16 17:56:42	2023-05-16 17:56:46	1684231006LMiA.mp3	\N		1	2023-05-16 10:00:05	2023-05-16 10:00:05	35
1460	\N	\N	2	2	2023-05-16 17:56:57	2023-05-16 17:56:59	1684231020POkb.mp3	\N		1	2023-05-16 10:00:05	2023-05-16 10:00:05	35
1461	\N	\N	2	1	2023-05-16 18:18:12	2023-05-16 18:18:13	1684232293Q91V.mp3	\N		1	2023-05-16 10:20:04	2023-05-16 10:20:04	35
1462	\N	\N	2	\N	2023-05-16 18:18:13	2023-05-16 18:18:13	1684232294JFRM.mp3	\N		1	2023-05-16 10:20:04	2023-05-16 10:20:04	35
1463	\N	\N	2	3	2023-05-16 18:18:14	2023-05-16 18:18:17	16842322979dNl.mp3	\N		1	2023-05-16 10:20:04	2023-05-16 10:20:04	35
1464	\N	\N	2	1	2023-05-17 10:47:14	2023-05-17 10:47:15	1684291635id1P.mp3	\N		1	2023-05-17 02:50:05	2023-05-17 02:50:05	35
1467	\N	\N	2	3	2023-05-18 13:59:08	2023-05-18 13:59:11	1684389552sP7V.mp3	\N		1	2023-05-18 06:00:05	2023-05-18 06:00:05	35
1468	\N	\N	2	\N	2023-05-18 14:29:00	2023-05-18 14:29:00	1684391341YouV.mp3	\N		1	2023-05-18 06:30:05	2023-05-18 06:30:05	35
1469	\N	\N	2	1	2023-05-18 14:38:17	2023-05-18 14:38:18	1684391899tZ6j.mp3	\N		1	2023-05-18 06:40:04	2023-05-18 06:40:04	35
1470	\N	\N	2	3	2023-05-18 14:38:20	2023-05-18 14:38:23	1684391904UCAd.mp3	\N		1	2023-05-18 06:40:04	2023-05-18 06:40:04	35
1471	\N	\N	2	2	2023-05-18 14:38:30	2023-05-18 14:38:32	1684391913NEPV.mp3	\N		1	2023-05-18 06:40:04	2023-05-18 06:40:04	35
1472	\N	\N	2	2	2023-05-18 14:41:00	2023-05-18 14:41:02	1684392062CYly.mp3	\N		1	2023-05-18 06:50:05	2023-05-18 06:50:05	35
1473	\N	\N	2	4	2023-05-18 14:49:03	2023-05-18 14:49:07	1684392548j3oO.mp3	\N		1	2023-05-18 06:50:05	2023-05-18 06:50:05	35
1474	\N	\N	2	6	2023-05-18 14:49:25	2023-05-18 14:49:31	1684392571rNXD.mp3	\N		1	2023-05-18 06:50:05	2023-05-18 06:50:05	35
1475	\N	\N	2	3	2023-05-18 14:49:43	2023-05-18 14:49:46	1684392586PAhe.mp3	\N		1	2023-05-18 06:50:05	2023-05-18 06:50:05	35
1476	\N	\N	2	1	2023-05-18 14:49:50	2023-05-18 14:49:51	1684392592jCTH.mp3	\N		1	2023-05-18 06:50:05	2023-05-18 06:50:05	35
1477	\N	\N	2	1	2023-05-18 14:49:56	2023-05-18 14:49:57	1684392597N0gy.mp3	\N		1	2023-05-18 06:50:05	2023-05-18 06:50:05	35
1478	\N	\N	2	\N	2023-05-22 11:17:46	2023-05-22 11:17:46	1684725467koSA.mp3	\N		1	2023-05-22 03:20:04	2023-05-22 03:20:04	35
1484	\N	\N	2	2	2023-05-23 09:38:11	2023-05-23 09:38:13	1684805894dRKz.mp3	\N		1	2023-05-23 01:40:05	2023-05-23 01:40:05	35
1485	\N	\N	2	\N	2023-05-23 10:02:43	2023-05-23 10:02:43	1684807364hRrw.mp3	\N		1	2023-05-23 02:10:05	2023-05-23 02:10:05	35
1486	\N	\N	2	\N	2023-05-23 10:05:07	2023-05-23 10:05:07	16848075085Qbh.mp3	\N		1	2023-05-23 02:10:05	2023-05-23 02:10:05	35
1487	\N	\N	2	\N	2023-05-23 10:07:24	2023-05-23 10:07:24	1684807645aX6T.mp3	\N		1	2023-05-23 02:10:05	2023-05-23 02:10:05	35
1488	\N	\N	2	\N	2023-05-30 09:10:45	2023-05-30 09:10:45	1685409045aAyx.mp3	\N		1	2023-05-30 01:20:05	2023-05-30 01:20:05	35
1489	\N	\N	2	3	2023-05-30 09:11:03	2023-05-30 09:11:06	1685409067lTXz.mp3	\N		1	2023-05-30 01:20:05	2023-05-30 01:20:05	35
1490	\N	\N	2	3	2023-05-30 09:14:31	2023-05-30 09:14:34	1685409274iwB5.mp3	\N		1	2023-05-30 01:20:05	2023-05-30 01:20:05	35
1491	\N	\N	2	\N	2023-05-30 09:16:03	2023-05-30 09:16:03	1685409363wbe5.mp3	\N		1	2023-05-30 01:20:05	2023-05-30 01:20:05	35
1492	\N	\N	2	1	2023-05-30 16:25:25	2023-05-30 16:25:26	1685435126gzar.mp3	\N		1	2023-05-30 08:30:05	2023-05-30 08:30:05	35
1493	\N	\N	2	\N	2023-05-30 16:28:37	2023-05-30 16:28:37	16854353181oWQ.mp3	\N		1	2023-05-30 08:30:05	2023-05-30 08:30:05	35
1494	\N	\N	2	\N	2023-05-30 16:29:04	2023-05-30 16:29:04	1685435345Qsbf.mp3	\N		1	2023-05-30 08:30:05	2023-05-30 08:30:05	35
1495	\N	\N	2	4	2023-05-30 16:29:11	2023-05-30 16:29:15	1685435355v4bI.mp3	\N		1	2023-05-30 08:30:05	2023-05-30 08:30:05	35
1496	\N	\N	2	5	2023-05-30 16:52:34	2023-05-30 16:52:39	168543676061Mw.mp3	\N		1	2023-05-30 09:00:05	2023-05-30 09:00:05	35
1497	\N	\N	2	5	2023-05-30 16:52:55	2023-05-30 16:53:00	1685436780Rmg3.mp3	\N		1	2023-05-30 09:00:05	2023-05-30 09:00:05	35
1498	\N	\N	2	\N	2023-05-30 16:54:04	2023-05-30 16:54:04	1685436844jT2k.mp3	\N		1	2023-05-30 09:00:05	2023-05-30 09:00:05	35
1499	\N	\N	2	3	2023-05-30 17:06:56	2023-05-30 17:06:59	1685437620z6Ag.mp3	\N		1	2023-05-30 09:10:05	2023-05-30 09:10:05	35
1500	\N	\N	2	16	2023-05-30 17:07:13	2023-05-30 17:07:29	1685437649LUKT.mp3	\N		1	2023-05-30 09:10:05	2023-05-30 09:10:05	35
1501	\N	\N	2	1	2023-05-30 17:08:09	2023-05-30 17:08:10	1685437690WMEz.mp3	\N		1	2023-05-30 09:10:05	2023-05-30 09:10:05	35
1502	\N	\N	2	2	2023-05-30 17:08:22	2023-05-30 17:08:24	1685437705zjcu.mp3	\N		1	2023-05-30 09:10:05	2023-05-30 09:10:05	35
1503	\N	\N	2	4	2023-05-30 17:08:35	2023-05-30 17:08:39	1685437719rRCY.mp3	\N		1	2023-05-30 09:10:05	2023-05-30 09:10:05	35
1504	\N	\N	2	4	2023-05-30 17:12:44	2023-05-30 17:12:48	1685437969XPPi.mp3	\N		1	2023-05-30 09:20:05	2023-05-30 09:20:05	35
1505	\N	\N	2	\N	2023-06-01 13:43:14	2023-06-01 13:43:14	1685598194XagA.mp3	\N		1	2023-06-01 05:50:06	2023-06-01 05:50:06	35
1506	\N	\N	2	11	2023-06-01 13:44:15	2023-06-01 13:44:26	1685598267yQDs.mp3	\N		1	2023-06-01 05:50:06	2023-06-01 05:50:06	35
1507	\N	\N	2	1	2023-06-01 13:46:06	2023-06-01 13:46:07	1685598368L5cv.mp3	\N		1	2023-06-01 05:50:06	2023-06-01 05:50:06	35
1508	\N	\N	2	1	2023-06-01 13:46:21	2023-06-01 13:46:22	16855983838WXg.mp3	\N		1	2023-06-01 05:50:06	2023-06-01 05:50:06	35
1509	\N	\N	2	12	2023-06-01 13:48:44	2023-06-01 13:48:56	1685598537DwXl.mp3	\N		1	2023-06-01 05:50:06	2023-06-01 05:50:06	35
1510	\N	\N	2	2	2023-06-01 14:16:05	2023-06-01 14:16:07	16856001686Oht.mp3	\N		1	2023-06-01 06:20:05	2023-06-01 06:20:05	35
1511	\N	\N	2	3	2023-06-01 14:20:47	2023-06-01 14:20:50	1685600451J32g.mp3	\N		1	2023-06-01 06:30:06	2023-06-01 06:30:06	35
1512	\N	\N	2	6	2023-06-01 14:22:21	2023-06-01 14:22:27	1685600548EGfh.mp3	\N		1	2023-06-01 06:30:06	2023-06-01 06:30:06	35
1513	\N	\N	2	6	2023-06-01 14:23:52	2023-06-01 14:23:58	1685600638115A.mp3	\N		1	2023-06-01 06:30:06	2023-06-01 06:30:06	35
1514	\N	\N	2	6	2023-06-01 14:24:34	2023-06-01 14:24:40	1685600681dOQ5.mp3	\N		1	2023-06-01 06:30:06	2023-06-01 06:30:06	35
1515	\N	\N	2	2	2023-06-01 14:27:29	2023-06-01 14:27:31	1685600851GIze.mp3	\N		1	2023-06-01 06:30:06	2023-06-01 06:30:06	35
1516	\N	\N	2	2	2023-06-01 14:28:26	2023-06-01 14:28:28	1685600910nL4n.mp3	\N		1	2023-06-01 06:30:06	2023-06-01 06:30:06	35
1517	\N	\N	2	3	2023-06-01 14:30:32	2023-06-01 14:30:35	16856010357Ys3.mp3	\N		1	2023-06-01 06:40:05	2023-06-01 06:40:05	35
1518	\N	\N	2	5	2023-06-01 14:46:26	2023-06-01 14:46:31	1685601992z6sz.mp3	\N		1	2023-06-01 06:50:04	2023-06-01 06:50:04	35
1519	\N	\N	2	1	2023-06-01 14:54:21	2023-06-01 14:54:22	1685602462j9aL.mp3	\N		1	2023-06-01 07:00:05	2023-06-01 07:00:05	35
1520	\N	\N	2	4	2023-06-01 14:54:56	2023-06-01 14:55:00	1685602500P4Js.mp3	\N		1	2023-06-01 07:00:05	2023-06-01 07:00:05	35
1521	\N	\N	2	\N	2023-06-02 10:33:28	2023-06-02 10:33:28	1685673208lNsY.mp3	\N		1	2023-06-02 02:40:05	2023-06-02 02:40:05	35
1522	\N	\N	2	4	2023-06-02 10:35:43	2023-06-02 10:35:47	1685673348yhDJ.mp3	\N		1	2023-06-02 02:40:05	2023-06-02 02:40:05	35
1523	\N	\N	2	1	2023-06-02 11:08:50	2023-06-02 11:08:51	1685675331AzOz.mp3	\N		1	2023-06-02 03:10:05	2023-06-02 03:10:05	35
1524	\N	\N	2	3	2023-06-05 12:11:51	2023-06-05 12:11:54	1685938314AsQw.mp3	\N		1	2023-06-05 04:20:05	2023-06-05 04:20:05	35
1525	\N	\N	2	1	2023-06-05 12:12:11	2023-06-05 12:12:12	1685938333gktg.mp3	\N		1	2023-06-05 04:20:05	2023-06-05 04:20:05	35
1526	\N	\N	2	6	2023-06-05 12:12:30	2023-06-05 12:12:36	1685938357ffbh.mp3	\N		1	2023-06-05 04:20:05	2023-06-05 04:20:05	35
1528	\N	\N	2	4	2023-06-07 15:39:03	2023-06-07 15:39:07	1686123548Jffm.mp3	\N		1	2023-06-07 07:40:04	2023-06-07 07:40:04	35
1529	\N	\N	2	3	2023-06-07 15:42:21	2023-06-07 15:42:24	1686123745xrBH.mp3	\N		1	2023-06-07 07:50:05	2023-06-07 07:50:05	35
1530	\N	\N	2	3	2023-06-07 15:42:25	2023-06-07 15:42:28	1686123748KplI.mp3	\N		1	2023-06-07 07:50:05	2023-06-07 07:50:05	35
1531	\N	\N	2	\N	2023-06-08 14:27:29	2023-06-08 14:27:29	1686205650Im9r.mp3	\N		1	2023-06-08 06:30:06	2023-06-08 06:30:06	35
1548	\N	\N	2	1	2023-09-13 12:07:04	2023-09-13 12:07:05	1694578026THki.mp3	\N		1	2023-09-13 12:10:02	2023-09-13 12:10:02	35
1549	\N	\N	2	1	2023-09-13 12:07:22	2023-09-13 12:07:23	1694578044nFvX.mp3	\N		1	2023-09-13 12:10:02	2023-09-13 12:10:02	35
1550	\N	\N	2	2	2023-09-13 12:11:16	2023-09-13 12:11:18	1694578278Z7uV.mp3	\N		1	2023-09-13 12:20:02	2023-09-13 12:20:02	35
1551	\N	\N	2	1	2023-09-13 12:11:20	2023-09-13 12:11:21	1694578282miui.mp3	\N		1	2023-09-13 12:20:02	2023-09-13 12:20:02	35
1552	\N	\N	2	1	2023-09-13 12:14:59	2023-09-13 12:15:00	1694578501bb8n.mp3	\N		1	2023-09-13 12:20:02	2023-09-13 12:20:02	35
1553	\N	\N	2	2	2023-09-13 12:15:02	2023-09-13 12:15:04	16945785043moB.mp3	\N		1	2023-09-13 12:20:02	2023-09-13 12:20:02	35
1554	\N	\N	2	1	2023-09-14 16:45:05	2023-09-14 16:45:06	16946811079fpw.mp3	\N		1	2023-09-14 16:50:02	2023-09-14 16:50:02	35
1555	\N	\N	2	2	2023-09-14 16:45:08	2023-09-14 16:45:10	1694681110zaKn.mp3	\N		1	2023-09-14 16:50:02	2023-09-14 16:50:02	35
1556	\N	\N	2	3	2023-09-14 16:45:41	2023-09-14 16:45:44	1694681144vgCY.mp3	\N		1	2023-09-14 16:50:02	2023-09-14 16:50:02	35
1557	\N	\N	2	3	2023-09-14 16:45:45	2023-09-14 16:45:48	1694681148wP0a.mp3	\N		1	2023-09-14 16:50:02	2023-09-14 16:50:02	35
1558	\N	\N	2	\N	2023-09-14 16:52:06	2023-09-14 16:52:06	16946815261bIF.mp3	\N		1	2023-09-14 17:00:02	2023-09-14 17:00:02	35
1559	\N	\N	2	\N	2023-09-14 16:52:15	2023-09-14 16:52:15	1694681536gXqX.mp3	\N		1	2023-09-14 17:00:02	2023-09-14 17:00:02	35
1560	\N	\N	2	\N	2023-09-14 16:52:19	2023-09-14 16:52:19	16946815397YAe.mp3	\N		1	2023-09-14 17:00:02	2023-09-14 17:00:02	35
1561	\N	\N	2	1	2023-09-14 16:52:36	2023-09-14 16:52:37	1694681557GcBg.mp3	\N		1	2023-09-14 17:00:02	2023-09-14 17:00:02	35
1562	\N	\N	2	\N	2023-09-18 13:16:15	2023-09-18 13:16:15	16950141750p4s.mp3	\N		1	2023-09-18 13:20:02	2023-09-18 13:20:02	35
1563	\N	\N	2	\N	2023-09-18 13:16:16	2023-09-18 13:16:16	16950141771wik.mp3	\N		1	2023-09-18 13:20:02	2023-09-18 13:20:02	35
1564	\N	\N	2	1	2023-09-18 13:16:18	2023-09-18 13:16:19	1695014179MkM4.mp3	\N		1	2023-09-18 13:20:02	2023-09-18 13:20:02	35
1565	\N	\N	2	1	2023-09-18 13:16:20	2023-09-18 13:16:21	1695014182d503.mp3	\N		1	2023-09-18 13:20:02	2023-09-18 13:20:02	35
1566	\N	\N	2	1	2023-09-18 13:16:22	2023-09-18 13:16:23	16950141840Do2.mp3	\N		1	2023-09-18 13:20:02	2023-09-18 13:20:02	35
1567	\N	\N	2	\N	2023-09-18 13:16:36	2023-09-18 13:16:36	16950141976nRF.mp3	\N		1	2023-09-18 13:20:02	2023-09-18 13:20:02	35
1568	\N	\N	2	\N	2023-10-07 13:00:18	2023-10-07 13:00:18	16966548268mB3.mp3	\N		1	2023-10-07 13:10:02	2023-10-07 13:10:02	35
1569	\N	\N	2	2	2023-10-07 13:00:51	2023-10-07 13:00:53	1696654853Uk9X.mp3	\N		1	2023-10-07 13:10:02	2023-10-07 13:10:02	35
1570	\N	\N	2	1	2023-10-07 13:00:57	2023-10-07 13:00:58	1696654860NV7L.mp3	\N		1	2023-10-07 13:10:02	2023-10-07 13:10:02	35
1571	\N	\N	2	\N	2023-10-07 13:01:01	2023-10-07 13:01:01	1696654862FbPU.mp3	\N		1	2023-10-07 13:10:02	2023-10-07 13:10:02	35
1572	\N	\N	2	3	2023-10-07 13:04:33	2023-10-07 13:04:36	1696655076POq8.mp3	\N		1	2023-10-07 13:10:02	2023-10-07 13:10:02	35
1573	\N	\N	2	\N	2023-10-17 16:23:27	2023-10-17 16:23:27	1697531008iPRA.mp3	\N		1	2023-10-17 16:30:04	2023-10-17 16:30:04	35
1574	\N	\N	2	1	2023-10-17 16:23:30	2023-10-17 16:23:31	169753101107RJ.mp3	\N		1	2023-10-17 16:30:04	2023-10-17 16:30:04	35
1575	\N	\N	2	1	2023-10-17 16:23:35	2023-10-17 16:23:36	1697531017wK8o.mp3	\N		1	2023-10-17 16:30:04	2023-10-17 16:30:04	35
1576	\N	\N	2	1	2023-10-17 16:23:38	2023-10-17 16:23:39	1697531020FGej.mp3	\N		1	2023-10-17 16:30:04	2023-10-17 16:30:04	35
1577	\N	\N	2	1	2023-10-17 16:23:43	2023-10-17 16:23:44	1697531025F6Xa.mp3	\N		1	2023-10-17 16:30:04	2023-10-17 16:30:04	35
1578	\N	\N	2	1	2023-10-17 16:24:03	2023-10-17 16:24:04	16975310446dKg.mp3	\N		1	2023-10-17 16:30:04	2023-10-17 16:30:04	35
1579	\N	\N	2	1	2023-10-17 16:24:06	2023-10-17 16:24:07	1697531047ADEt.mp3	\N		1	2023-10-17 16:30:04	2023-10-17 16:30:04	35
1580	\N	\N	2	1	2023-10-17 16:24:09	2023-10-17 16:24:10	16975310519hQl.mp3	\N		1	2023-10-17 16:30:04	2023-10-17 16:30:04	35
1581	\N	\N	2	\N	2023-10-17 16:24:28	2023-10-17 16:24:28	1697531069bg9V.mp3	\N		1	2023-10-17 16:30:04	2023-10-17 16:30:04	35
1582	\N	\N	2	\N	2023-10-17 16:24:29	2023-10-17 16:24:29	1697531070TGNR.mp3	\N		1	2023-10-17 16:30:04	2023-10-17 16:30:04	35
1583	\N	\N	2	\N	2023-10-17 16:24:30	2023-10-17 16:24:30	169753107118Dx.mp3	\N		1	2023-10-17 16:30:04	2023-10-17 16:30:04	35
1584	\N	\N	2	\N	2023-10-17 16:24:33	2023-10-17 16:24:33	1697531074R04t.mp3	\N		1	2023-10-17 16:30:04	2023-10-17 16:30:04	35
1585	\N	\N	2	\N	2023-10-17 16:24:34	2023-10-17 16:24:34	1697531075KT3V.mp3	\N		1	2023-10-17 16:30:04	2023-10-17 16:30:04	35
1586	\N	\N	2	\N	2023-10-17 16:24:36	2023-10-17 16:24:36	1697531078pnaA.mp3	\N		1	2023-10-17 16:30:04	2023-10-17 16:30:04	35
1587	\N	\N	2	\N	2023-10-17 16:24:38	2023-10-17 16:24:38	16975310798ypd.mp3	\N		1	2023-10-17 16:30:04	2023-10-17 16:30:04	35
1588	\N	\N	2	2	2023-10-17 16:24:41	2023-10-17 16:24:43	16975310836IXf.mp3	\N		1	2023-10-17 16:30:04	2023-10-17 16:30:04	35
1589	\N	\N	2	1	2023-10-17 16:24:43	2023-10-17 16:24:44	1697531085wZgX.mp3	\N		1	2023-10-17 16:30:04	2023-10-17 16:30:04	35
1590	\N	\N	2	1	2023-10-17 16:24:45	2023-10-17 16:24:46	16975310863w8i.mp3	\N		1	2023-10-17 16:30:04	2023-10-17 16:30:04	35
1591	\N	\N	2	1	2023-10-17 16:24:46	2023-10-17 16:24:47	16975310872ayq.mp3	\N		1	2023-10-17 16:30:04	2023-10-17 16:30:04	35
1592	\N	\N	2	\N	2023-10-17 16:24:59	2023-10-17 16:24:59	1697531099m2la.mp3	\N		1	2023-10-17 16:30:04	2023-10-17 16:30:04	35
1593	\N	\N	2	\N	2023-10-17 16:25:00	2023-10-17 16:25:00	1697531101lyn2.mp3	\N		1	2023-10-17 16:30:04	2023-10-17 16:30:04	35
1594	\N	\N	2	1	2023-10-17 16:25:05	2023-10-17 16:25:06	1697531107DvXP.mp3	\N		1	2023-10-17 16:30:04	2023-10-17 16:30:04	35
1595	\N	\N	2	\N	2023-10-17 16:25:07	2023-10-17 16:25:07	1697531108zkV1.mp3	\N		1	2023-10-17 16:30:04	2023-10-17 16:30:04	35
1596	\N	\N	2	1	2023-10-17 16:25:08	2023-10-17 16:25:09	16975311090XQQ.mp3	\N		1	2023-10-17 16:30:04	2023-10-17 16:30:04	35
1597	\N	\N	2	\N	2023-10-17 16:25:10	2023-10-17 16:25:10	1697531110bUsn.mp3	\N		1	2023-10-17 16:30:04	2023-10-17 16:30:04	35
1598	\N	\N	2	\N	2023-10-17 16:25:11	2023-10-17 16:25:11	16975311112DH7.mp3	\N		1	2023-10-17 16:30:04	2023-10-17 16:30:04	35
1599	\N	\N	2	1	2023-10-17 16:25:19	2023-10-17 16:25:20	16975311219LHE.mp3	\N		1	2023-10-17 16:30:04	2023-10-17 16:30:04	35
1600	\N	\N	2	\N	2023-10-17 16:25:23	2023-10-17 16:25:23	1697531124xxXO.mp3	\N		1	2023-10-17 16:30:04	2023-10-17 16:30:04	35
1601	\N	\N	2	1	2023-10-17 16:25:24	2023-10-17 16:25:25	1697531126gVxQ.mp3	\N		1	2023-10-17 16:30:04	2023-10-17 16:30:04	35
1602	\N	\N	2	1	2023-10-17 16:25:32	2023-10-17 16:25:33	1697531133f8Q5.mp3	\N		1	2023-10-17 16:30:04	2023-10-17 16:30:04	35
1603	\N	\N	2	1	2023-10-17 16:25:36	2023-10-17 16:25:37	1697531138rbjX.mp3	\N		1	2023-10-17 16:30:04	2023-10-17 16:30:04	35
1604	\N	\N	2	1	2023-10-17 16:25:38	2023-10-17 16:25:39	16975311408cUR.mp3	\N		1	2023-10-17 16:30:04	2023-10-17 16:30:04	35
1605	\N	\N	2	\N	2023-10-17 16:26:02	2023-10-17 16:26:02	1697531163rGEM.mp3	\N		1	2023-10-17 16:30:04	2023-10-17 16:30:04	35
1606	\N	\N	2	1	2023-10-17 16:26:03	2023-10-17 16:26:04	1697531165ixaX.mp3	\N		1	2023-10-17 16:30:04	2023-10-17 16:30:04	35
1607	\N	\N	2	\N	2023-10-18 08:59:52	2023-10-18 08:59:52	1697590793BwcI.mp3	\N		1	2023-10-18 09:00:02	2023-10-18 09:00:02	35
1608	\N	\N	2	\N	2023-10-18 11:53:45	2023-10-18 11:53:45	1697601226NMzI.mp3	\N		1	2023-10-18 12:00:02	2023-10-18 12:00:02	35
1609	\N	\N	2	\N	2023-10-18 11:53:47	2023-10-18 11:53:47	1697601228vpu4.mp3	\N		1	2023-10-18 12:00:02	2023-10-18 12:00:02	35
1610	\N	\N	2	1	2023-10-18 11:53:51	2023-10-18 11:53:52	1697601232exKZ.mp3	\N		1	2023-10-18 12:00:02	2023-10-18 12:00:02	35
1611	\N	\N	2	\N	2023-10-18 11:53:57	2023-10-18 11:53:57	1697601238mVdW.mp3	\N		1	2023-10-18 12:00:02	2023-10-18 12:00:02	35
1612	\N	\N	2	1	2023-10-18 11:54:01	2023-10-18 11:54:02	1697601242nnAl.mp3	\N		1	2023-10-18 12:00:02	2023-10-18 12:00:02	35
1613	\N	\N	2	\N	2023-10-18 13:53:47	2023-10-18 13:53:47	1697608428UEws.mp3	\N		1	2023-10-18 14:00:02	2023-10-18 14:00:02	35
1614	\N	\N	2	1	2023-10-18 13:53:48	2023-10-18 13:53:49	1697608430WDgl.mp3	\N		1	2023-10-18 14:00:02	2023-10-18 14:00:02	35
1615	\N	\N	2	\N	2023-10-18 15:07:48	2023-10-18 15:07:48	169761286960gI.mp3	\N		1	2023-10-18 15:10:02	2023-10-18 15:10:02	35
1616	\N	\N	2	2	2023-10-18 15:07:49	2023-10-18 15:07:51	1697612871XL9R.mp3	\N		1	2023-10-18 15:10:02	2023-10-18 15:10:02	35
1617	\N	\N	2	1	2023-10-18 15:07:51	2023-10-18 15:07:52	1697612872hofd.mp3	\N		1	2023-10-18 15:10:02	2023-10-18 15:10:02	35
1618	\N	\N	2	\N	2023-10-18 15:07:53	2023-10-18 15:07:53	1697612874q8Ta.mp3	\N		1	2023-10-18 15:10:02	2023-10-18 15:10:02	35
1619	\N	\N	2	\N	2023-10-18 15:07:54	2023-10-18 15:07:54	1697612875BGUx.mp3	\N		1	2023-10-18 15:10:02	2023-10-18 15:10:02	35
1620	\N	\N	2	1	2023-10-18 15:08:51	2023-10-18 15:08:52	1697612932VOpq.mp3	\N		1	2023-10-18 15:10:02	2023-10-18 15:10:02	35
1621	\N	\N	2	1	2023-10-18 15:08:53	2023-10-18 15:08:54	1697612934RxIP.mp3	\N		1	2023-10-18 15:10:02	2023-10-18 15:10:02	35
1622	\N	\N	2	\N	2023-10-18 15:09:32	2023-10-18 15:09:32	1697612973Vz3Q.mp3	\N		1	2023-10-18 15:10:02	2023-10-18 15:10:02	35
1623	\N	\N	2	\N	2023-10-18 15:10:53	2023-10-18 15:10:53	1697613053OvNJ.mp3	\N		1	2023-10-18 15:20:02	2023-10-18 15:20:02	35
1624	\N	\N	2	\N	2023-10-18 15:10:58	2023-10-18 15:10:58	1697613059qLCq.mp3	\N		1	2023-10-18 15:20:02	2023-10-18 15:20:02	35
1625	\N	\N	2	1	2023-10-18 15:11:02	2023-10-18 15:11:03	1697613064sS7K.mp3	\N		1	2023-10-18 15:20:02	2023-10-18 15:20:02	35
1626	\N	\N	2	1	2023-10-18 15:11:31	2023-10-18 15:11:32	1697613092iDPw.mp3	\N		1	2023-10-18 15:20:02	2023-10-18 15:20:02	35
1627	\N	\N	2	4	2023-10-20 15:11:17	2023-10-20 15:11:21	1697785883IPsf.mp3	\N		1	2023-10-20 15:20:02	2023-10-20 15:20:02	35
1628	\N	\N	2	3	2023-10-20 15:11:29	2023-10-20 15:11:32	1697785893xWbe.mp3	\N		1	2023-10-20 15:20:02	2023-10-20 15:20:02	35
1629	\N	\N	2	3	2023-10-20 15:11:37	2023-10-20 15:11:40	16977859000RMH.mp3	\N		1	2023-10-20 15:20:02	2023-10-20 15:20:02	35
1630	\N	\N	2	\N	2023-10-20 15:12:46	2023-10-20 15:12:46	1697785967UzhR.mp3	\N		1	2023-10-20 15:20:02	2023-10-20 15:20:02	35
1631	\N	\N	2	1	2023-10-23 10:50:25	2023-10-23 10:50:26	1698029427Soz1.mp3	\N		1	2023-10-23 11:00:03	2023-10-23 11:00:03	35
1632	\N	\N	2	\N	2023-10-23 14:39:39	2023-10-23 14:39:39	1698043180nSCC.mp3	\N		1	2023-10-23 14:40:02	2023-10-23 14:40:02	35
1633	\N	\N	2	\N	2023-10-23 14:39:50	2023-10-23 14:39:50	169804319072Xu.mp3	\N		1	2023-10-23 14:40:02	2023-10-23 14:40:02	35
1634	\N	\N	2	\N	2023-10-26 09:36:46	2023-10-26 09:36:46	1698284207VHRJ.mp3	\N		1	2023-10-26 09:40:02	2023-10-26 09:40:02	35
1635	\N	\N	2	1	2023-10-26 09:36:48	2023-10-26 09:36:49	16982842092JGQ.mp3	\N		1	2023-10-26 09:40:02	2023-10-26 09:40:02	35
1636	\N	\N	2	1	2023-10-26 09:37:17	2023-10-26 09:37:18	1698284239Beva.mp3	\N		1	2023-10-26 09:40:02	2023-10-26 09:40:02	35
1637	\N	\N	2	1	2023-10-26 09:37:20	2023-10-26 09:37:21	1698284241a5Jz.mp3	\N		1	2023-10-26 09:40:02	2023-10-26 09:40:02	35
1638	\N	\N	2	1	2023-10-26 09:37:23	2023-10-26 09:37:24	16982842448oEf.mp3	\N		1	2023-10-26 09:40:02	2023-10-26 09:40:02	35
1639	\N	\N	2	1	2023-10-26 09:37:27	2023-10-26 09:37:28	1698284249JNoC.mp3	\N		1	2023-10-26 09:40:02	2023-10-26 09:40:02	35
1640	\N	\N	2	1	2023-10-26 09:37:32	2023-10-26 09:37:33	1698284254HOUJ.mp3	\N		1	2023-10-26 09:40:02	2023-10-26 09:40:02	35
1641	\N	\N	2	\N	2023-10-26 09:37:34	2023-10-26 09:37:34	1698284255t3S8.mp3	\N		1	2023-10-26 09:40:02	2023-10-26 09:40:02	35
1642	\N	\N	2	1	2023-10-26 09:38:08	2023-10-26 09:38:09	1698284290uI7m.mp3	\N		1	2023-10-26 09:40:02	2023-10-26 09:40:02	35
1643	\N	\N	2	\N	2023-10-26 09:38:10	2023-10-26 09:38:10	1698284290uU0y.mp3	\N		1	2023-10-26 09:40:02	2023-10-26 09:40:02	35
1644	\N	\N	2	12	2023-10-26 09:38:15	2023-10-26 09:38:27	1698284309LulH.mp3	\N		1	2023-10-26 09:40:02	2023-10-26 09:40:02	35
1645	\N	\N	2	2	2023-10-26 09:39:21	2023-10-26 09:39:23	1698284364uy9D.mp3	\N		1	2023-10-26 09:40:02	2023-10-26 09:40:02	35
1646	\N	\N	2	21	2023-10-26 09:39:24	2023-10-26 09:39:45	1698284387FFO4.mp3	\N		1	2023-10-26 09:40:02	2023-10-26 09:40:02	35
1647	\N	\N	2	1	2023-10-26 09:39:48	2023-10-26 09:39:49	1698284389Ejj3.mp3	\N		1	2023-10-26 09:40:02	2023-10-26 09:40:02	35
1648	\N	\N	2	1	2023-10-26 09:39:54	2023-10-26 09:39:55	1698284397I4Wb.mp3	\N		1	2023-10-26 09:40:02	2023-10-26 09:40:02	35
1649	\N	\N	2	1	2023-10-26 09:40:13	2023-10-26 09:40:14	1698284414YHbm.mp3	\N		1	2023-10-26 09:50:02	2023-10-26 09:50:02	35
1650	\N	\N	2	1	2023-10-26 09:40:23	2023-10-26 09:40:24	1698284425bUTP.mp3	\N		1	2023-10-26 09:50:02	2023-10-26 09:50:02	35
1651	\N	\N	2	\N	2023-10-26 09:40:45	2023-10-26 09:40:45	1698284445EXjk.mp3	\N		1	2023-10-26 09:50:02	2023-10-26 09:50:02	35
1652	\N	\N	2	\N	2023-10-26 09:52:47	2023-10-26 09:52:47	16982851687ZlO.mp3	\N		1	2023-10-26 10:00:01	2023-10-26 10:00:01	35
1653	\N	\N	2	1	2023-10-26 09:52:51	2023-10-26 09:52:52	1698285173i2xa.mp3	\N		1	2023-10-26 10:00:01	2023-10-26 10:00:01	35
1654	\N	\N	2	\N	2023-10-26 09:53:00	2023-10-26 09:53:00	1698285180grNF.mp3	\N		1	2023-10-26 10:00:01	2023-10-26 10:00:01	35
1655	\N	\N	2	\N	2023-10-26 09:55:11	2023-10-26 09:55:11	1698285311XdnH.mp3	\N		1	2023-10-26 10:00:01	2023-10-26 10:00:01	35
1656	\N	\N	2	1	2023-10-26 09:55:12	2023-10-26 09:55:13	1698285314iZ9n.mp3	\N		1	2023-10-26 10:00:01	2023-10-26 10:00:01	35
1657	\N	\N	2	\N	2023-10-26 09:55:27	2023-10-26 09:55:27	1698285327X2C8.mp3	\N		1	2023-10-26 10:00:01	2023-10-26 10:00:01	35
1658	\N	\N	2	\N	2023-10-26 09:55:36	2023-10-26 09:55:36	16982853374XgN.mp3	\N		1	2023-10-26 10:00:01	2023-10-26 10:00:01	35
1659	\N	\N	2	1	2023-10-26 09:55:41	2023-10-26 09:55:42	1698285342rNsp.mp3	\N		1	2023-10-26 10:00:01	2023-10-26 10:00:01	35
1660	\N	\N	2	1	2023-10-27 10:48:32	2023-10-27 10:48:33	1698374914NZMV.mp3	\N		1	2023-10-27 10:50:02	2023-10-27 10:50:02	35
1661	\N	\N	2	2	2023-10-27 10:51:06	2023-10-27 10:51:08	1698375068gIlr.mp3	\N		1	2023-10-27 11:00:02	2023-10-27 11:00:02	35
1662	\N	\N	2	1	2023-10-27 10:51:10	2023-10-27 10:51:11	1698375072Hawc.mp3	\N		1	2023-10-27 11:00:02	2023-10-27 11:00:02	35
1663	\N	\N	2	2	2023-10-27 16:22:31	2023-10-27 16:22:33	1698394954QT9I.mp3	\N		1	2023-10-27 16:30:02	2023-10-27 16:30:02	35
1664	\N	\N	2	2	2023-10-27 16:23:57	2023-10-27 16:23:59	1698395039S94J.mp3	\N		1	2023-10-27 16:30:02	2023-10-27 16:30:02	35
1665	\N	\N	2	4	2023-10-27 16:24:07	2023-10-27 16:24:11	1698395051MD2r.mp3	\N		1	2023-10-27 16:30:02	2023-10-27 16:30:02	35
1666	\N	\N	2	4	2023-10-27 16:24:13	2023-10-27 16:24:17	1698395057O46v.mp3	\N		1	2023-10-27 16:30:02	2023-10-27 16:30:02	35
1667	\N	\N	2	1	2023-10-27 16:24:22	2023-10-27 16:24:23	1698395063jxCc.mp3	\N		1	2023-10-27 16:30:02	2023-10-27 16:30:02	35
1668	\N	\N	2	5	2023-10-27 16:24:26	2023-10-27 16:24:31	1698395072vLFP.mp3	\N		1	2023-10-27 16:30:02	2023-10-27 16:30:02	35
1669	\N	\N	2	2	2023-10-27 16:24:34	2023-10-27 16:24:36	1698395076ZGMK.mp3	\N		1	2023-10-27 16:30:02	2023-10-27 16:30:02	35
1670	\N	\N	2	4	2023-10-27 16:30:08	2023-10-27 16:30:12	1698395412GYEP.mp3	\N		1	2023-10-27 16:40:02	2023-10-27 16:40:02	35
1671	\N	\N	2	5	2023-10-27 16:30:15	2023-10-27 16:30:20	1698395421hgwW.mp3	\N		1	2023-10-27 16:40:02	2023-10-27 16:40:02	35
1672	\N	\N	2	7	2023-10-27 16:30:24	2023-10-27 16:30:31	1698395432aWo7.mp3	\N		1	2023-10-27 16:40:02	2023-10-27 16:40:02	35
1673	\N	\N	2	3	2023-10-27 16:30:32	2023-10-27 16:30:35	1698395436pnhe.mp3	\N		1	2023-10-27 16:40:02	2023-10-27 16:40:02	35
1674	\N	\N	2	2	2023-10-27 16:30:38	2023-10-27 16:30:40	1698395441n6W2.mp3	\N		1	2023-10-27 16:40:02	2023-10-27 16:40:02	35
1675	\N	\N	2	1	2023-10-31 14:32:57	2023-10-31 14:32:58	1698733979ttM3.mp3	\N		1	2023-10-31 14:40:02	2023-10-31 14:40:02	35
1676	\N	\N	2	1	2023-10-31 15:12:11	2023-10-31 15:12:12	1698736333ahmy.mp3	\N		1	2023-10-31 15:20:02	2023-10-31 15:20:02	35
1677	\N	\N	2	2	2023-10-31 15:12:16	2023-10-31 15:12:18	1698736339k1bi.mp3	\N		1	2023-10-31 15:20:02	2023-10-31 15:20:02	35
1678	\N	\N	2	1	2023-10-31 15:12:36	2023-10-31 15:12:37	169873635881EP.mp3	\N		1	2023-10-31 15:20:02	2023-10-31 15:20:02	35
1679	\N	\N	2	2	2023-10-31 15:12:41	2023-10-31 15:12:43	16987363642s2T.mp3	\N		1	2023-10-31 15:20:02	2023-10-31 15:20:02	35
1680	\N	\N	2	\N	2023-10-31 15:13:07	2023-10-31 15:13:07	1698736388Jj9M.mp3	\N		1	2023-10-31 15:20:02	2023-10-31 15:20:02	35
1681	\N	\N	2	1	2023-10-31 15:13:24	2023-10-31 15:13:25	1698736406PQg9.mp3	\N		1	2023-10-31 15:20:02	2023-10-31 15:20:02	35
1682	\N	\N	2	2	2023-10-31 15:13:28	2023-10-31 15:13:30	1698736411Ya7f.mp3	\N		1	2023-10-31 15:20:02	2023-10-31 15:20:02	35
1683	\N	\N	2	6	2023-10-31 15:14:08	2023-10-31 15:14:14	1698736454OaU9.mp3	\N		1	2023-10-31 15:20:02	2023-10-31 15:20:02	35
1684	\N	\N	2	3	2023-10-31 15:14:14	2023-10-31 15:14:17	1698736458pBUV.mp3	\N		1	2023-10-31 15:20:02	2023-10-31 15:20:02	35
1685	\N	\N	2	2	2023-10-31 15:17:35	2023-10-31 15:17:37	1698736657dagW.mp3	\N		1	2023-10-31 15:20:02	2023-10-31 15:20:02	35
1686	\N	\N	2	3	2023-10-31 15:17:45	2023-10-31 15:17:48	1698736669sJ9c.mp3	\N		1	2023-10-31 15:20:02	2023-10-31 15:20:02	35
1687	\N	\N	2	3	2023-10-31 15:17:53	2023-10-31 15:17:56	1698736677CIJw.mp3	\N		1	2023-10-31 15:20:02	2023-10-31 15:20:02	35
1688	\N	\N	2	4	2023-10-31 15:17:57	2023-10-31 15:18:01	1698736682a9nj.mp3	\N		1	2023-10-31 15:20:02	2023-10-31 15:20:02	35
1689	\N	\N	2	3	2023-10-31 15:18:02	2023-10-31 15:18:05	1698736686Ala7.mp3	\N		1	2023-10-31 15:20:02	2023-10-31 15:20:02	35
1690	\N	\N	2	2	2023-10-31 15:22:30	2023-10-31 15:22:32	1698736953n8TN.mp3	\N		1	2023-10-31 15:30:02	2023-10-31 15:30:02	35
1691	\N	\N	2	2	2023-10-31 15:22:37	2023-10-31 15:22:39	1698736960Yy0o.mp3	\N		1	2023-10-31 15:30:02	2023-10-31 15:30:02	35
1692	\N	\N	2	2	2023-10-31 15:23:05	2023-10-31 15:23:07	1698736987qruc.mp3	\N		1	2023-10-31 15:30:02	2023-10-31 15:30:02	35
1693	\N	\N	2	2	2023-10-31 15:23:10	2023-10-31 15:23:12	1698736992gebj.mp3	\N		1	2023-10-31 15:30:02	2023-10-31 15:30:02	35
1694	\N	\N	2	7	2023-10-31 15:23:13	2023-10-31 15:23:20	16987370012trg.mp3	\N		1	2023-10-31 15:30:02	2023-10-31 15:30:02	35
1695	\N	\N	2	2	2023-10-31 15:24:10	2023-10-31 15:24:12	1698737052xBf2.mp3	\N		1	2023-10-31 15:30:02	2023-10-31 15:30:02	35
1696	\N	\N	2	1	2023-10-31 15:24:19	2023-10-31 15:24:20	1698737061cvB7.mp3	\N		1	2023-10-31 15:30:02	2023-10-31 15:30:02	35
1697	\N	\N	2	1	2023-10-31 15:24:23	2023-10-31 15:24:24	16987370650vR5.mp3	\N		1	2023-10-31 15:30:02	2023-10-31 15:30:02	35
1698	\N	\N	2	3	2023-10-31 15:24:25	2023-10-31 15:24:28	1698737069SELG.mp3	\N		1	2023-10-31 15:30:02	2023-10-31 15:30:02	35
1699	\N	\N	2	1	2023-10-31 15:24:29	2023-10-31 15:24:30	1698737070voGB.mp3	\N		1	2023-10-31 15:30:02	2023-10-31 15:30:02	35
1700	\N	\N	2	1	2023-10-31 15:24:31	2023-10-31 15:24:32	1698737072wUlb.mp3	\N		1	2023-10-31 15:30:02	2023-10-31 15:30:02	35
1701	\N	\N	2	1	2023-10-31 15:24:33	2023-10-31 15:24:34	1698737075DBks.mp3	\N		1	2023-10-31 15:30:02	2023-10-31 15:30:02	35
1702	\N	\N	2	2	2023-10-31 15:24:51	2023-10-31 15:24:53	1698737094QhRs.mp3	\N		1	2023-10-31 15:30:02	2023-10-31 15:30:02	35
1703	\N	\N	2	5	2023-10-31 15:24:56	2023-10-31 15:25:01	1698737102FJI1.mp3	\N		1	2023-10-31 15:30:02	2023-10-31 15:30:02	35
1704	\N	\N	2	3	2023-10-31 15:25:02	2023-10-31 15:25:05	1698737105nHAW.mp3	\N		1	2023-10-31 15:30:02	2023-10-31 15:30:02	35
1705	\N	\N	2	4	2023-10-31 15:27:32	2023-10-31 15:27:36	1698737256HYLG.mp3	\N		1	2023-10-31 15:30:02	2023-10-31 15:30:02	35
1706	\N	\N	2	6	2023-10-31 15:28:23	2023-10-31 15:28:29	1698737310vsgp.mp3	\N		1	2023-10-31 15:30:02	2023-10-31 15:30:02	35
1707	\N	\N	2	1	2023-10-31 15:28:32	2023-10-31 15:28:33	1698737314oJaq.mp3	\N		1	2023-10-31 15:30:02	2023-10-31 15:30:02	35
1708	\N	\N	2	6	2023-10-31 15:28:50	2023-10-31 15:28:56	16987373373Mru.mp3	\N		1	2023-10-31 15:30:02	2023-10-31 15:30:02	35
1709	\N	\N	2	\N	2023-10-31 15:28:58	2023-10-31 15:28:58	1698737339VuWq.mp3	\N		1	2023-10-31 15:30:02	2023-10-31 15:30:02	35
1710	\N	\N	2	4	2023-10-31 15:29:02	2023-10-31 15:29:06	1698737346ALwV.mp3	\N		1	2023-10-31 15:30:02	2023-10-31 15:30:02	35
1711	\N	\N	2	\N	2023-10-31 15:30:11	2023-10-31 15:30:11	1698737412BUDv.mp3	\N		1	2023-10-31 15:40:02	2023-10-31 15:40:02	35
1712	\N	\N	2	3	2023-10-31 15:30:14	2023-10-31 15:30:17	1698737418w6oh.mp3	\N		1	2023-10-31 15:40:02	2023-10-31 15:40:02	35
1713	\N	\N	2	\N	2023-10-31 15:30:34	2023-10-31 15:30:34	1698737435ZqWt.mp3	\N		1	2023-10-31 15:40:02	2023-10-31 15:40:02	35
1714	\N	\N	2	2	2023-10-31 15:30:35	2023-10-31 15:30:37	1698737438c8ed.mp3	\N		1	2023-10-31 15:40:02	2023-10-31 15:40:02	35
1715	\N	\N	2	2	2023-10-31 15:31:00	2023-10-31 15:31:02	1698737463sc22.mp3	\N		1	2023-10-31 15:40:02	2023-10-31 15:40:02	35
1716	\N	\N	2	4	2023-10-31 15:31:22	2023-10-31 15:31:26	1698737486ojIy.mp3	\N		1	2023-10-31 15:40:02	2023-10-31 15:40:02	35
1717	\N	\N	2	2	2023-10-31 15:35:22	2023-10-31 15:35:24	16987377256QUq.mp3	\N		1	2023-10-31 15:40:02	2023-10-31 15:40:02	35
1718	\N	\N	2	3	2023-10-31 15:35:34	2023-10-31 15:35:37	16987377386RWm.mp3	\N		1	2023-10-31 15:40:02	2023-10-31 15:40:02	35
1719	\N	\N	2	2	2023-10-31 15:39:25	2023-10-31 15:39:27	1698737967kz6f.mp3	\N		1	2023-10-31 15:40:02	2023-10-31 15:40:02	35
1720	\N	\N	2	2	2023-10-31 15:39:35	2023-10-31 15:39:37	1698737978iMXh.mp3	\N		1	2023-10-31 15:40:02	2023-10-31 15:40:02	35
1721	\N	\N	2	5	2023-10-31 15:40:30	2023-10-31 15:40:35	1698738036y67N.mp3	\N		1	2023-10-31 15:50:02	2023-10-31 15:50:02	35
1722	\N	\N	2	1	2023-10-31 15:40:47	2023-10-31 15:40:48	16987380492fdn.mp3	\N		1	2023-10-31 15:50:02	2023-10-31 15:50:02	35
1723	\N	\N	2	5	2023-10-31 15:42:15	2023-10-31 15:42:20	1698738140ZzNr.mp3	\N		1	2023-10-31 15:50:02	2023-10-31 15:50:02	35
1724	\N	\N	2	2	2023-10-31 15:42:55	2023-10-31 15:42:57	1698738177eNEf.mp3	\N		1	2023-10-31 15:50:02	2023-10-31 15:50:02	35
1725	\N	\N	2	3	2023-10-31 15:42:58	2023-10-31 15:43:01	1698738182A52y.mp3	\N		1	2023-10-31 15:50:02	2023-10-31 15:50:02	35
1726	\N	\N	2	1	2023-10-31 15:43:56	2023-10-31 15:43:57	1698738238doYT.mp3	\N		1	2023-10-31 15:50:02	2023-10-31 15:50:02	35
1727	\N	\N	2	1	2023-10-31 15:45:00	2023-10-31 15:45:01	1698738302RjX4.mp3	\N		1	2023-10-31 15:50:02	2023-10-31 15:50:02	35
1728	\N	\N	2	3	2023-10-31 15:45:04	2023-10-31 15:45:07	1698738308teIq.mp3	\N		1	2023-10-31 15:50:02	2023-10-31 15:50:02	35
1729	\N	\N	2	1	2023-10-31 15:45:09	2023-10-31 15:45:10	1698738310TsoT.mp3	\N		1	2023-10-31 15:50:02	2023-10-31 15:50:02	35
1730	\N	\N	2	8	2023-10-31 15:49:49	2023-10-31 15:49:57	1698738598ilq9.mp3	\N		1	2023-10-31 15:50:02	2023-10-31 15:50:02	35
1731	\N	\N	2	1	2023-10-31 15:49:59	2023-10-31 15:50:00	1698738601Yrt3.mp3	\N		1	2023-10-31 15:50:02	2023-10-31 15:50:02	35
1732	\N	\N	2	\N	2023-10-31 15:50:01	2023-10-31 15:50:01	1698738602adCl.mp3	\N		1	2023-10-31 15:50:02	2023-10-31 15:50:02	35
1733	\N	\N	2	2	2023-10-31 15:50:04	2023-10-31 15:50:06	1698738607d36i.mp3	\N		1	2023-10-31 16:00:02	2023-10-31 16:00:02	35
1734	\N	\N	2	8	2023-10-31 15:50:07	2023-10-31 15:50:15	1698738615AtS4.mp3	\N		1	2023-10-31 16:00:02	2023-10-31 16:00:02	35
1735	\N	\N	2	1	2023-10-31 15:50:17	2023-10-31 15:50:18	1698738618YpIq.mp3	\N		1	2023-10-31 16:00:02	2023-10-31 16:00:02	35
1736	\N	\N	2	1	2023-10-31 15:52:18	2023-10-31 15:52:19	1698738739iqOm.mp3	\N		1	2023-10-31 16:00:02	2023-10-31 16:00:02	35
1737	\N	\N	2	4	2023-10-31 15:52:19	2023-10-31 15:52:23	1698738743N1m0.mp3	\N		1	2023-10-31 16:00:02	2023-10-31 16:00:02	35
1738	\N	\N	2	2	2023-10-31 15:52:24	2023-10-31 15:52:26	1698738746CAwq.mp3	\N		1	2023-10-31 16:00:02	2023-10-31 16:00:02	35
1739	\N	\N	2	4	2023-10-31 15:53:14	2023-10-31 15:53:18	1698738798C0eb.mp3	\N		1	2023-10-31 16:00:02	2023-10-31 16:00:02	35
1740	\N	\N	2	2	2023-10-31 15:53:19	2023-10-31 15:53:21	1698738801eMmm.mp3	\N		1	2023-10-31 16:00:02	2023-10-31 16:00:02	35
1741	\N	\N	2	1	2023-10-31 15:53:23	2023-10-31 15:53:24	1698738805ndZu.mp3	\N		1	2023-10-31 16:00:02	2023-10-31 16:00:02	35
1742	\N	\N	2	1	2023-10-31 15:53:29	2023-10-31 15:53:30	1698738811PPxN.mp3	\N		1	2023-10-31 16:00:02	2023-10-31 16:00:02	35
1743	\N	\N	2	\N	2023-10-31 15:53:30	2023-10-31 15:53:30	1698738811ftLy.mp3	\N		1	2023-10-31 16:00:02	2023-10-31 16:00:02	35
1744	\N	\N	2	1	2023-10-31 15:53:37	2023-10-31 15:53:38	1698738818vRuo.mp3	\N		1	2023-10-31 16:00:02	2023-10-31 16:00:02	35
1745	\N	\N	2	9	2023-10-31 15:53:56	2023-10-31 15:54:05	1698738846yejQ.mp3	\N		1	2023-10-31 16:00:02	2023-10-31 16:00:02	35
1746	\N	\N	2	\N	2023-10-31 15:54:06	2023-10-31 15:54:06	1698738847fFuX.mp3	\N		1	2023-10-31 16:00:02	2023-10-31 16:00:02	35
1747	\N	\N	2	1	2023-10-31 15:54:06	2023-10-31 15:54:07	1698738847CDGt.mp3	\N		1	2023-10-31 16:00:02	2023-10-31 16:00:02	35
1748	\N	\N	2	5	2023-10-31 15:54:20	2023-10-31 15:54:25	1698738866ZO6U.mp3	\N		1	2023-10-31 16:00:02	2023-10-31 16:00:02	35
1749	\N	\N	2	3	2023-10-31 15:54:29	2023-10-31 15:54:32	1698738872aXkn.mp3	\N		1	2023-10-31 16:00:02	2023-10-31 16:00:02	35
1750	\N	\N	2	1	2023-10-31 15:54:35	2023-10-31 15:54:36	1698738876Cbrd.mp3	\N		1	2023-10-31 16:00:02	2023-10-31 16:00:02	35
1751	\N	\N	2	4	2023-10-31 15:54:43	2023-10-31 15:54:47	16987388888V7h.mp3	\N		1	2023-10-31 16:00:02	2023-10-31 16:00:02	35
1752	\N	\N	2	1	2023-10-31 15:54:53	2023-10-31 15:54:54	1698738895mksr.mp3	\N		1	2023-10-31 16:00:02	2023-10-31 16:00:02	35
1753	\N	\N	2	4	2023-10-31 15:54:54	2023-10-31 15:54:58	16987388982qZA.mp3	\N		1	2023-10-31 16:00:02	2023-10-31 16:00:02	35
1754	\N	\N	2	1	2023-10-31 15:55:29	2023-10-31 15:55:30	1698738931a38h.mp3	\N		1	2023-10-31 16:00:02	2023-10-31 16:00:02	35
1755	\N	\N	2	1	2023-10-31 15:55:35	2023-10-31 15:55:36	1698738937sMLq.mp3	\N		1	2023-10-31 16:00:02	2023-10-31 16:00:02	35
1756	\N	\N	2	16	2023-10-31 15:55:36	2023-10-31 15:55:52	1698738953a7TM.mp3	\N		1	2023-10-31 16:00:02	2023-10-31 16:00:02	35
1757	\N	\N	2	1	2023-10-31 15:55:58	2023-10-31 15:55:59	1698738959XYBo.mp3	\N		1	2023-10-31 16:00:02	2023-10-31 16:00:02	35
1758	\N	\N	2	2	2023-10-31 15:56:50	2023-10-31 15:56:52	1698739012jRVH.mp3	\N		1	2023-10-31 16:00:02	2023-10-31 16:00:02	35
1759	\N	\N	2	1	2023-10-31 15:58:41	2023-10-31 15:58:42	16987391228ngB.mp3	\N		1	2023-10-31 16:00:02	2023-10-31 16:00:02	35
1760	\N	\N	2	3	2023-10-31 15:58:48	2023-10-31 15:58:51	1698739132Sh6q.mp3	\N		1	2023-10-31 16:00:02	2023-10-31 16:00:02	35
1761	\N	\N	2	3	2023-10-31 15:58:51	2023-10-31 15:58:54	1698739135wCQq.mp3	\N		1	2023-10-31 16:00:02	2023-10-31 16:00:02	35
1762	\N	\N	2	1	2023-10-31 15:59:00	2023-10-31 15:59:01	1698739142OLbR.mp3	\N		1	2023-10-31 16:00:02	2023-10-31 16:00:02	35
1763	\N	\N	2	2	2023-10-31 15:59:14	2023-10-31 15:59:16	16987391564gwT.mp3	\N		1	2023-10-31 16:00:02	2023-10-31 16:00:02	35
1764	\N	\N	2	2	2023-10-31 15:59:29	2023-10-31 15:59:31	16987391723ES7.mp3	\N		1	2023-10-31 16:00:02	2023-10-31 16:00:02	35
1765	\N	\N	2	2	2023-10-31 15:59:40	2023-10-31 15:59:42	169873918235Ay.mp3	\N		1	2023-10-31 16:00:02	2023-10-31 16:00:02	35
1766	\N	\N	2	1	2023-10-31 15:59:44	2023-10-31 15:59:45	1698739187pyww.mp3	\N		1	2023-10-31 16:00:02	2023-10-31 16:00:02	35
1767	\N	\N	2	\N	2023-10-31 16:02:16	2023-10-31 16:02:16	1698739336VbfI.mp3	\N		1	2023-10-31 16:10:02	2023-10-31 16:10:02	35
1768	\N	\N	2	\N	2023-10-31 16:02:36	2023-10-31 16:02:36	1698739357HN1c.mp3	\N		1	2023-10-31 16:10:02	2023-10-31 16:10:02	35
1769	\N	\N	2	4	2023-10-31 16:02:37	2023-10-31 16:02:41	1698739361LrPx.mp3	\N		1	2023-10-31 16:10:02	2023-10-31 16:10:02	35
1770	\N	\N	2	1	2023-10-31 16:06:08	2023-10-31 16:06:09	1698739570jxcT.mp3	\N		1	2023-10-31 16:10:02	2023-10-31 16:10:02	35
1771	\N	\N	2	\N	2023-10-31 16:06:09	2023-10-31 16:06:09	1698739570OFre.mp3	\N		1	2023-10-31 16:10:02	2023-10-31 16:10:02	35
1772	\N	\N	2	2	2023-10-31 16:06:25	2023-10-31 16:06:27	1698739587F8qk.mp3	\N		1	2023-10-31 16:10:02	2023-10-31 16:10:02	35
1773	\N	\N	2	1	2023-10-31 16:06:29	2023-10-31 16:06:30	1698739591c3vj.mp3	\N		1	2023-10-31 16:10:02	2023-10-31 16:10:02	35
1774	\N	\N	2	5	2023-10-31 16:06:30	2023-10-31 16:06:35	1698739595rlCH.mp3	\N		1	2023-10-31 16:10:02	2023-10-31 16:10:02	35
1775	\N	\N	2	1	2023-10-31 16:06:47	2023-10-31 16:06:48	16987396099Wnc.mp3	\N		1	2023-10-31 16:10:02	2023-10-31 16:10:02	35
1776	\N	\N	2	2	2023-10-31 16:06:48	2023-10-31 16:06:50	16987396102eHM.mp3	\N		1	2023-10-31 16:10:02	2023-10-31 16:10:02	35
1777	\N	\N	2	5	2023-10-31 16:06:51	2023-10-31 16:06:56	1698739617nORC.mp3	\N		1	2023-10-31 16:10:02	2023-10-31 16:10:02	35
1778	\N	\N	2	4	2023-10-31 16:07:01	2023-10-31 16:07:05	1698739626TxY6.mp3	\N		1	2023-10-31 16:10:02	2023-10-31 16:10:02	35
1779	\N	\N	2	12	2023-10-31 16:13:07	2023-10-31 16:13:19	1698739999MVCh.mp3	\N		1	2023-10-31 16:20:02	2023-10-31 16:20:02	35
1780	\N	\N	2	1	2023-10-31 16:13:48	2023-10-31 16:13:49	1698740029TkUK.mp3	\N		1	2023-10-31 16:20:02	2023-10-31 16:20:02	35
1781	\N	\N	2	3	2023-10-31 16:13:49	2023-10-31 16:13:52	1698740033L6ZB.mp3	\N		1	2023-10-31 16:20:02	2023-10-31 16:20:02	35
1782	\N	\N	2	1	2023-10-31 16:13:53	2023-10-31 16:13:54	1698740035k6Q5.mp3	\N		1	2023-10-31 16:20:02	2023-10-31 16:20:02	35
1783	\N	\N	2	4	2023-10-31 16:13:57	2023-10-31 16:14:01	16987400421N7Q.mp3	\N		1	2023-10-31 16:20:02	2023-10-31 16:20:02	35
1784	\N	\N	2	1	2023-10-31 16:14:05	2023-10-31 16:14:06	1698740047BXU6.mp3	\N		1	2023-10-31 16:20:02	2023-10-31 16:20:02	35
1785	\N	\N	2	4	2023-10-31 16:14:35	2023-10-31 16:14:39	1698740079SmeU.mp3	\N		1	2023-10-31 16:20:02	2023-10-31 16:20:02	35
1786	\N	\N	2	2	2023-10-31 16:15:46	2023-10-31 16:15:48	1698740148jepS.mp3	\N		1	2023-10-31 16:20:02	2023-10-31 16:20:02	35
1787	\N	\N	2	1	2023-10-31 16:17:58	2023-10-31 16:17:59	1698740280vj1d.mp3	\N		1	2023-10-31 16:20:02	2023-10-31 16:20:02	35
1788	\N	\N	2	1	2023-10-31 16:18:26	2023-10-31 16:18:27	1698740308VGAt.mp3	\N		1	2023-10-31 16:20:02	2023-10-31 16:20:02	35
1789	\N	\N	2	\N	2023-10-31 16:20:22	2023-10-31 16:20:22	1698740422nNTX.mp3	\N		1	2023-10-31 16:30:02	2023-10-31 16:30:02	35
1790	\N	\N	2	2	2023-10-31 16:20:32	2023-10-31 16:20:34	1698740434UoNK.mp3	\N		1	2023-10-31 16:30:02	2023-10-31 16:30:02	35
1791	\N	\N	2	\N	2023-10-31 16:24:08	2023-10-31 16:24:08	1698740649jaup.mp3	\N		1	2023-10-31 16:30:02	2023-10-31 16:30:02	35
1792	\N	\N	2	\N	2023-10-31 16:24:16	2023-10-31 16:24:16	1698740657k8EN.mp3	\N		1	2023-10-31 16:30:02	2023-10-31 16:30:02	35
1793	\N	\N	2	2	2023-10-31 16:25:56	2023-10-31 16:25:58	1698740758f9ac.mp3	\N		1	2023-10-31 16:30:02	2023-10-31 16:30:02	35
1794	\N	\N	2	5	2023-10-31 16:26:05	2023-10-31 16:26:10	1698740770ahSL.mp3	\N		1	2023-10-31 16:30:02	2023-10-31 16:30:02	35
1795	\N	\N	2	3	2023-10-31 16:26:13	2023-10-31 16:26:16	1698740776WiBv.mp3	\N		1	2023-10-31 16:30:02	2023-10-31 16:30:02	35
1796	\N	\N	2	1	2023-10-31 16:28:15	2023-10-31 16:28:16	1698740897OCxi.mp3	\N		1	2023-10-31 16:30:02	2023-10-31 16:30:02	35
1797	\N	\N	2	\N	2023-10-31 16:28:51	2023-10-31 16:28:51	1698740932PIGL.mp3	\N		1	2023-10-31 16:30:02	2023-10-31 16:30:02	35
1798	\N	\N	2	2	2023-10-31 16:37:41	2023-10-31 16:37:43	1698741464kvyJ.mp3	\N		1	2023-10-31 16:40:02	2023-10-31 16:40:02	35
1799	\N	\N	2	1	2023-11-02 11:17:44	2023-11-02 11:17:45	1698895065SBJX.mp3	\N		1	2023-11-02 11:20:02	2023-11-02 11:20:02	35
1800	\N	\N	2	1	2023-11-02 11:17:46	2023-11-02 11:17:47	1698895067Wvic.mp3	\N		1	2023-11-02 11:20:02	2023-11-02 11:20:02	35
1801	\N	\N	2	\N	2023-11-02 11:17:49	2023-11-02 11:17:49	1698895070N0nJ.mp3	\N		1	2023-11-02 11:20:02	2023-11-02 11:20:02	35
1802	\N	\N	2	1	2023-11-02 11:19:22	2023-11-02 11:19:23	1698895164U2hg.mp3	\N		1	2023-11-02 11:20:02	2023-11-02 11:20:02	35
1803	\N	\N	2	2	2023-11-02 11:19:32	2023-11-02 11:19:34	1698895175NKtO.mp3	\N		1	2023-11-02 11:20:02	2023-11-02 11:20:02	35
1804	\N	\N	2	2	2023-11-02 11:19:36	2023-11-02 11:19:38	16988951796Yn7.mp3	\N		1	2023-11-02 11:20:02	2023-11-02 11:20:02	35
1805	\N	\N	2	\N	2023-11-02 11:19:40	2023-11-02 11:19:40	1698895181uPNy.mp3	\N		1	2023-11-02 11:20:02	2023-11-02 11:20:02	35
1806	\N	\N	2	\N	2023-11-02 11:19:41	2023-11-02 11:19:41	16988951825hy3.mp3	\N		1	2023-11-02 11:20:02	2023-11-02 11:20:02	35
1807	\N	\N	2	1	2023-11-02 11:19:42	2023-11-02 11:19:43	1698895183oxn2.mp3	\N		1	2023-11-02 11:20:02	2023-11-02 11:20:02	35
1808	\N	\N	2	2	2023-11-02 11:21:17	2023-11-02 11:21:19	1698895279ERxm.mp3	\N		1	2023-11-02 11:30:02	2023-11-02 11:30:02	35
1809	\N	\N	2	\N	2023-11-02 11:21:20	2023-11-02 11:21:20	1698895281HJiH.mp3	\N		1	2023-11-02 11:30:02	2023-11-02 11:30:02	35
1810	\N	\N	2	\N	2023-11-02 11:21:41	2023-11-02 11:21:41	1698895302Nytc.mp3	\N		1	2023-11-02 11:30:02	2023-11-02 11:30:02	35
1811	\N	\N	2	1	2023-11-02 11:21:42	2023-11-02 11:21:43	16988953047GqR.mp3	\N		1	2023-11-02 11:30:02	2023-11-02 11:30:02	35
1812	\N	\N	2	1	2023-11-02 11:22:36	2023-11-02 11:22:37	1698895357aIiH.mp3	\N		1	2023-11-02 11:30:02	2023-11-02 11:30:02	35
1813	\N	\N	2	1	2023-11-02 11:23:03	2023-11-02 11:23:04	1698895385G5Jk.mp3	\N		1	2023-11-02 11:30:02	2023-11-02 11:30:02	35
1814	\N	\N	2	\N	2023-11-02 11:23:05	2023-11-02 11:23:05	1698895385VjnY.mp3	\N		1	2023-11-02 11:30:02	2023-11-02 11:30:02	35
1815	\N	\N	2	\N	2023-11-02 11:23:31	2023-11-02 11:23:31	1698895412m5PF.mp3	\N		1	2023-11-02 11:30:02	2023-11-02 11:30:02	35
1816	\N	\N	2	1	2023-11-02 11:23:36	2023-11-02 11:23:37	1698895418s9UO.mp3	\N		1	2023-11-02 11:30:02	2023-11-02 11:30:02	35
1817	\N	\N	2	1	2023-11-02 11:23:43	2023-11-02 11:23:44	1698895425L8id.mp3	\N		1	2023-11-02 11:30:02	2023-11-02 11:30:02	35
1818	\N	\N	2	1	2023-11-02 11:23:51	2023-11-02 11:23:52	1698895432TPy3.mp3	\N		1	2023-11-02 11:30:02	2023-11-02 11:30:02	35
1819	\N	\N	2	1	2023-11-02 11:23:53	2023-11-02 11:23:54	1698895434Vdum.mp3	\N		1	2023-11-02 11:30:02	2023-11-02 11:30:02	35
1820	\N	\N	2	3	2023-11-02 11:23:56	2023-11-02 11:23:59	1698895439zzks.mp3	\N		1	2023-11-02 11:30:02	2023-11-02 11:30:02	35
1821	\N	\N	2	\N	2023-11-02 11:24:25	2023-11-02 11:24:25	1698895465ETnB.mp3	\N		1	2023-11-02 11:30:02	2023-11-02 11:30:02	35
1822	\N	\N	2	1	2023-11-02 11:24:28	2023-11-02 11:24:29	16988954712k1T.mp3	\N		1	2023-11-02 11:30:02	2023-11-02 11:30:02	35
1823	\N	\N	2	\N	2023-11-02 11:25:21	2023-11-02 11:25:21	16988955220O3B.mp3	\N		1	2023-11-02 11:30:02	2023-11-02 11:30:02	35
1824	\N	\N	2	5	2023-11-02 11:25:59	2023-11-02 11:26:04	1698895564TYBq.mp3	\N		1	2023-11-02 11:30:02	2023-11-02 11:30:02	35
1825	\N	\N	2	\N	2023-11-02 11:26:19	2023-11-02 11:26:19	1698895579ad0L.mp3	\N		1	2023-11-02 11:30:02	2023-11-02 11:30:02	35
1826	\N	\N	2	2	2023-11-02 11:26:20	2023-11-02 11:26:22	1698895582YCug.mp3	\N		1	2023-11-02 11:30:02	2023-11-02 11:30:02	35
1827	\N	\N	2	3	2023-11-02 11:26:25	2023-11-02 11:26:28	1698895588SvVt.mp3	\N		1	2023-11-02 11:30:02	2023-11-02 11:30:02	35
1828	\N	\N	2	1	2023-11-02 11:26:30	2023-11-02 11:26:31	16988955927RgJ.mp3	\N		1	2023-11-02 11:30:02	2023-11-02 11:30:02	35
1829	\N	\N	2	\N	2023-11-02 11:26:37	2023-11-02 11:26:37	1698895598nsxQ.mp3	\N		1	2023-11-02 11:30:02	2023-11-02 11:30:02	35
1830	\N	\N	2	\N	2023-11-02 11:28:48	2023-11-02 11:28:48	169889572916K1.mp3	\N		1	2023-11-02 11:30:02	2023-11-02 11:30:02	35
1831	\N	\N	2	\N	2023-11-02 11:29:02	2023-11-02 11:29:02	169889574243SF.mp3	\N		1	2023-11-02 11:30:02	2023-11-02 11:30:02	35
1832	\N	\N	2	\N	2023-11-02 11:29:19	2023-11-02 11:29:19	1698895759NeUB.mp3	\N		1	2023-11-02 11:30:02	2023-11-02 11:30:02	35
1833	\N	\N	2	\N	2023-11-02 11:29:24	2023-11-02 11:29:24	1698895765Txvk.mp3	\N		1	2023-11-02 11:30:02	2023-11-02 11:30:02	35
1834	\N	\N	2	1	2023-11-02 11:29:54	2023-11-02 11:29:55	1698895796OWk0.mp3	\N		1	2023-11-02 11:30:02	2023-11-02 11:30:02	35
1835	\N	\N	2	3	2023-11-02 11:33:31	2023-11-02 11:33:34	1698896014lpKV.mp3	\N		1	2023-11-02 11:40:02	2023-11-02 11:40:02	35
1836	\N	\N	2	\N	2023-11-02 11:33:35	2023-11-02 11:33:35	1698896016hv1y.mp3	\N		1	2023-11-02 11:40:02	2023-11-02 11:40:02	35
1837	\N	\N	2	1	2023-11-02 11:33:54	2023-11-02 11:33:55	1698896035hxev.mp3	\N		1	2023-11-02 11:40:02	2023-11-02 11:40:02	35
1838	\N	\N	2	\N	2023-11-02 11:34:26	2023-11-02 11:34:26	1698896067fy4r.mp3	\N		1	2023-11-02 11:40:02	2023-11-02 11:40:02	35
1839	\N	\N	2	4	2023-11-02 11:34:35	2023-11-02 11:34:39	1698896080He7T.mp3	\N		1	2023-11-02 11:40:02	2023-11-02 11:40:02	35
1840	\N	\N	2	1	2023-11-02 11:34:43	2023-11-02 11:34:44	1698896085vJkX.mp3	\N		1	2023-11-02 11:40:02	2023-11-02 11:40:02	35
1841	\N	\N	2	2	2023-11-02 11:34:45	2023-11-02 11:34:47	1698896087DvzS.mp3	\N		1	2023-11-02 11:40:02	2023-11-02 11:40:02	35
1842	\N	\N	2	1	2023-11-02 11:35:08	2023-11-02 11:35:09	1698896110G6dj.mp3	\N		1	2023-11-02 11:40:02	2023-11-02 11:40:02	35
1843	\N	\N	2	2	2023-11-02 11:35:12	2023-11-02 11:35:14	1698896114osat.mp3	\N		1	2023-11-02 11:40:02	2023-11-02 11:40:02	35
1844	\N	\N	2	1	2023-11-02 11:35:24	2023-11-02 11:35:25	1698896125kL2C.mp3	\N		1	2023-11-02 11:40:02	2023-11-02 11:40:02	35
1845	\N	\N	2	1	2023-11-02 11:35:29	2023-11-02 11:35:30	1698896131vkU0.mp3	\N		1	2023-11-02 11:40:02	2023-11-02 11:40:02	35
1846	\N	\N	2	1	2023-11-02 11:35:31	2023-11-02 11:35:32	1698896133w6vl.mp3	\N		1	2023-11-02 11:40:02	2023-11-02 11:40:02	35
1847	\N	\N	2	2	2023-11-02 11:35:35	2023-11-02 11:35:37	1698896138ReSM.mp3	\N		1	2023-11-02 11:40:02	2023-11-02 11:40:02	35
1848	\N	\N	2	1	2023-11-02 11:35:38	2023-11-02 11:35:39	1698896140hxzW.mp3	\N		1	2023-11-02 11:40:02	2023-11-02 11:40:02	35
1849	\N	\N	2	\N	2023-11-02 11:35:40	2023-11-02 11:35:40	1698896141upAf.mp3	\N		1	2023-11-02 11:40:02	2023-11-02 11:40:02	35
1850	\N	\N	2	1	2023-11-02 11:35:44	2023-11-02 11:35:45	1698896146TKYH.mp3	\N		1	2023-11-02 11:40:02	2023-11-02 11:40:02	35
1851	\N	\N	2	3	2023-11-02 11:35:46	2023-11-02 11:35:49	1698896150RDVW.mp3	\N		1	2023-11-02 11:40:02	2023-11-02 11:40:02	35
1852	\N	\N	2	1	2023-11-02 11:36:05	2023-11-02 11:36:06	1698896167mzEH.mp3	\N		1	2023-11-02 11:40:02	2023-11-02 11:40:02	35
1853	\N	\N	2	\N	2023-11-02 11:36:07	2023-11-02 11:36:07	1698896168o6wU.mp3	\N		1	2023-11-02 11:40:02	2023-11-02 11:40:02	35
1854	\N	\N	2	1	2023-11-02 11:36:13	2023-11-02 11:36:14	1698896175VQvZ.mp3	\N		1	2023-11-02 11:40:02	2023-11-02 11:40:02	35
1855	\N	\N	2	1	2023-11-02 11:38:56	2023-11-02 11:38:57	1698896337qaWP.mp3	\N		1	2023-11-02 11:40:02	2023-11-02 11:40:02	35
1856	\N	\N	2	\N	2023-11-02 11:39:33	2023-11-02 11:39:33	1698896373mGhE.mp3	\N		1	2023-11-02 11:40:02	2023-11-02 11:40:02	35
1857	\N	\N	2	1	2023-11-02 11:40:20	2023-11-02 11:40:21	1698896422EPB2.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1858	\N	\N	2	1	2023-11-02 11:40:23	2023-11-02 11:40:24	1698896425VFxd.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1859	\N	\N	2	2	2023-11-02 11:40:27	2023-11-02 11:40:29	1698896430bk64.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1860	\N	\N	2	\N	2023-11-02 11:40:31	2023-11-02 11:40:31	1698896432pk6h.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1861	\N	\N	2	1	2023-11-02 11:40:31	2023-11-02 11:40:32	1698896432aUzL.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1862	\N	\N	2	1	2023-11-02 11:40:34	2023-11-02 11:40:35	1698896435ZtAX.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1863	\N	\N	2	1	2023-11-02 11:40:56	2023-11-02 11:40:57	1698896457DPqy.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1864	\N	\N	2	1	2023-11-02 11:41:11	2023-11-02 11:41:12	1698896473fxJn.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1865	\N	\N	2	1	2023-11-02 11:41:14	2023-11-02 11:41:15	1698896476uMsW.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1866	\N	\N	2	1	2023-11-02 11:41:17	2023-11-02 11:41:18	1698896479MfQF.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1867	\N	\N	2	1	2023-11-02 11:41:20	2023-11-02 11:41:21	1698896481G4kg.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1868	\N	\N	2	1	2023-11-02 11:41:24	2023-11-02 11:41:25	1698896485I6NR.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1869	\N	\N	2	2	2023-11-02 11:41:26	2023-11-02 11:41:28	1698896488giMX.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1870	\N	\N	2	2	2023-11-02 11:41:32	2023-11-02 11:41:34	1698896495kw6B.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1871	\N	\N	2	1	2023-11-02 11:41:34	2023-11-02 11:41:35	16988964961Jou.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1872	\N	\N	2	2	2023-11-02 11:41:43	2023-11-02 11:41:45	1698896506w2PU.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1873	\N	\N	2	2	2023-11-02 11:41:46	2023-11-02 11:41:48	1698896509E2us.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1874	\N	\N	2	1	2023-11-02 11:41:49	2023-11-02 11:41:50	16988965112d9G.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1875	\N	\N	2	2	2023-11-02 11:41:52	2023-11-02 11:41:54	1698896514iGcf.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1876	\N	\N	2	1	2023-11-02 11:42:03	2023-11-02 11:42:04	1698896525Puow.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1877	\N	\N	2	\N	2023-11-02 11:42:52	2023-11-02 11:42:52	16988965731XFN.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1878	\N	\N	2	2	2023-11-02 11:42:53	2023-11-02 11:42:55	1698896576epXa.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1879	\N	\N	2	1	2023-11-02 11:42:58	2023-11-02 11:42:59	1698896580F8ue.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1880	\N	\N	2	1	2023-11-02 11:43:07	2023-11-02 11:43:08	1698896588t3Is.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1881	\N	\N	2	1	2023-11-02 11:43:09	2023-11-02 11:43:10	1698896591uLxI.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1882	\N	\N	2	\N	2023-11-02 11:43:15	2023-11-02 11:43:15	1698896597bNgP.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1883	\N	\N	2	\N	2023-11-02 11:43:50	2023-11-02 11:43:50	16988966301dfJ.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1884	\N	\N	2	1	2023-11-02 11:44:04	2023-11-02 11:44:05	1698896646rlDe.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1885	\N	\N	2	2	2023-11-02 11:44:07	2023-11-02 11:44:09	1698896650SYMW.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1886	\N	\N	2	1	2023-11-02 11:44:19	2023-11-02 11:44:20	1698896661PNtx.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1887	\N	\N	2	\N	2023-11-02 11:44:38	2023-11-02 11:44:38	1698896678UQTY.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1888	\N	\N	2	1	2023-11-02 11:45:12	2023-11-02 11:45:13	1698896713T2HN.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1889	\N	\N	2	1	2023-11-02 11:45:40	2023-11-02 11:45:41	16988967416gnh.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1890	\N	\N	2	\N	2023-11-02 11:45:53	2023-11-02 11:45:53	1698896753OfYd.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1891	\N	\N	2	\N	2023-11-02 11:46:27	2023-11-02 11:46:27	1698896788YFTk.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1892	\N	\N	2	1	2023-11-02 11:46:30	2023-11-02 11:46:31	1698896792x6UG.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1893	\N	\N	2	1	2023-11-02 11:46:32	2023-11-02 11:46:33	1698896794SfJd.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1894	\N	\N	2	1	2023-11-02 11:46:34	2023-11-02 11:46:35	1698896796BZGh.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1895	\N	\N	2	1	2023-11-02 11:46:36	2023-11-02 11:46:37	1698896798BPR1.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1896	\N	\N	2	3	2023-11-02 11:46:38	2023-11-02 11:46:41	16988968019bJS.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1897	\N	\N	2	3	2023-11-02 11:46:43	2023-11-02 11:46:46	1698896807QQio.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1898	\N	\N	2	2	2023-11-02 11:46:48	2023-11-02 11:46:50	1698896811DbJT.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1899	\N	\N	2	\N	2023-11-02 11:47:45	2023-11-02 11:47:45	16988968660tGT.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1900	\N	\N	2	1	2023-11-02 11:47:49	2023-11-02 11:47:50	1698896871Xz8R.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1901	\N	\N	2	\N	2023-11-02 11:47:52	2023-11-02 11:47:52	1698896873nFpv.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1902	\N	\N	2	\N	2023-11-02 11:48:07	2023-11-02 11:48:07	1698896887G033.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1903	\N	\N	2	1	2023-11-02 11:48:10	2023-11-02 11:48:11	1698896893GE5t.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1904	\N	\N	2	1	2023-11-02 11:48:14	2023-11-02 11:48:15	1698896896mZAp.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1905	\N	\N	2	\N	2023-11-02 11:48:16	2023-11-02 11:48:16	1698896897nv04.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1906	\N	\N	2	\N	2023-11-02 11:48:46	2023-11-02 11:48:46	1698896927IGHp.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1907	\N	\N	2	1	2023-11-02 11:48:48	2023-11-02 11:48:49	1698896930gYRO.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1908	\N	\N	2	4	2023-11-02 11:48:52	2023-11-02 11:48:56	1698896936gB3A.mp3	\N		1	2023-11-02 11:50:02	2023-11-02 11:50:02	35
1909	\N	\N	2	2	2023-11-02 11:50:09	2023-11-02 11:50:11	16988970125M2l.mp3	\N		1	2023-11-02 12:00:02	2023-11-02 12:00:02	35
1910	\N	\N	2	\N	2023-11-02 11:50:14	2023-11-02 11:50:14	1698897015QFJ5.mp3	\N		1	2023-11-02 12:00:02	2023-11-02 12:00:02	35
1911	\N	\N	2	\N	2023-11-02 11:50:39	2023-11-02 11:50:39	1698897040R2qm.mp3	\N		1	2023-11-02 12:00:02	2023-11-02 12:00:02	35
1912	\N	\N	2	1	2023-11-02 11:50:40	2023-11-02 11:50:41	1698897042M7Ud.mp3	\N		1	2023-11-02 12:00:02	2023-11-02 12:00:02	35
1913	\N	\N	2	\N	2023-11-02 11:50:42	2023-11-02 11:50:42	1698897043iJqa.mp3	\N		1	2023-11-02 12:00:02	2023-11-02 12:00:02	35
1914	\N	\N	2	1	2023-11-02 11:52:21	2023-11-02 11:52:22	1698897142PuHD.mp3	\N		1	2023-11-02 12:00:02	2023-11-02 12:00:02	35
1915	\N	\N	2	\N	2023-11-02 11:52:25	2023-11-02 11:52:25	1698897146FZ5R.mp3	\N		1	2023-11-02 12:00:02	2023-11-02 12:00:02	35
1916	\N	\N	2	1	2023-11-02 11:52:34	2023-11-02 11:52:35	1698897156GCXP.mp3	\N		1	2023-11-02 12:00:02	2023-11-02 12:00:02	35
1917	\N	\N	2	1	2023-11-02 11:52:38	2023-11-02 11:52:39	1698897160ACXe.mp3	\N		1	2023-11-02 12:00:02	2023-11-02 12:00:02	35
1918	\N	\N	2	2	2023-11-02 11:52:45	2023-11-02 11:52:47	1698897167oVye.mp3	\N		1	2023-11-02 12:00:02	2023-11-02 12:00:02	35
1919	\N	\N	2	2	2023-11-02 11:52:50	2023-11-02 11:52:52	1698897173txnz.mp3	\N		1	2023-11-02 12:00:02	2023-11-02 12:00:02	35
1920	\N	\N	2	1	2023-11-02 11:52:54	2023-11-02 11:52:55	1698897175y9RK.mp3	\N		1	2023-11-02 12:00:02	2023-11-02 12:00:02	35
1921	\N	\N	2	\N	2023-11-02 11:53:07	2023-11-02 11:53:07	169889718954yA.mp3	\N		1	2023-11-02 12:00:02	2023-11-02 12:00:02	35
1922	\N	\N	2	1	2023-11-02 11:53:12	2023-11-02 11:53:13	169889719422NR.mp3	\N		1	2023-11-02 12:00:02	2023-11-02 12:00:02	35
1923	\N	\N	2	1	2023-11-02 11:53:14	2023-11-02 11:53:15	1698897196mRbo.mp3	\N		1	2023-11-02 12:00:02	2023-11-02 12:00:02	35
1924	\N	\N	2	1	2023-11-02 11:53:16	2023-11-02 11:53:17	1698897198LdZm.mp3	\N		1	2023-11-02 12:00:02	2023-11-02 12:00:02	35
1925	\N	\N	2	4	2023-11-02 11:53:18	2023-11-02 11:53:22	1698897202DMji.mp3	\N		1	2023-11-02 12:00:02	2023-11-02 12:00:02	35
1926	\N	\N	2	1	2023-11-02 11:53:27	2023-11-02 11:53:28	1698897209LEwA.mp3	\N		1	2023-11-02 12:00:02	2023-11-02 12:00:02	35
1927	\N	\N	2	1	2023-11-02 11:53:30	2023-11-02 11:53:31	1698897212GUEQ.mp3	\N		1	2023-11-02 12:00:02	2023-11-02 12:00:02	35
1928	\N	\N	2	\N	2023-11-02 11:54:26	2023-11-02 11:54:26	16988972675PL4.mp3	\N		1	2023-11-02 12:00:02	2023-11-02 12:00:02	35
1929	\N	\N	2	3	2023-11-02 11:54:26	2023-11-02 11:54:29	1698897270xWJP.mp3	\N		1	2023-11-02 12:00:02	2023-11-02 12:00:02	35
1930	\N	\N	2	1	2023-11-02 11:54:36	2023-11-02 11:54:37	1698897277mIlY.mp3	\N		1	2023-11-02 12:00:02	2023-11-02 12:00:02	35
1931	\N	\N	2	\N	2023-11-02 11:54:49	2023-11-02 11:54:49	1698897289uGOT.mp3	\N		1	2023-11-02 12:00:02	2023-11-02 12:00:02	35
1932	\N	\N	2	\N	2023-11-02 11:54:50	2023-11-02 11:54:50	16988972918dsV.mp3	\N		1	2023-11-02 12:00:02	2023-11-02 12:00:02	35
1933	\N	\N	2	\N	2023-11-02 11:54:52	2023-11-02 11:54:52	1698897293uUqo.mp3	\N		1	2023-11-02 12:00:02	2023-11-02 12:00:02	35
1934	\N	\N	2	1	2023-11-02 11:54:54	2023-11-02 11:54:55	1698897296bARw.mp3	\N		1	2023-11-02 12:00:02	2023-11-02 12:00:02	35
1935	\N	\N	2	1	2023-11-02 11:55:45	2023-11-02 11:55:46	16988973474PJX.mp3	\N		1	2023-11-02 12:00:02	2023-11-02 12:00:02	35
1936	\N	\N	2	1	2023-11-02 11:56:49	2023-11-02 11:56:50	16988974119CbX.mp3	\N		1	2023-11-02 12:00:02	2023-11-02 12:00:02	35
1937	\N	\N	2	1	2023-11-07 10:46:54	2023-11-07 10:46:55	1699325217Og0i.mp3	\N		1	2023-11-07 10:50:02	2023-11-07 10:50:02	35
1938	\N	\N	2	1	2023-11-07 10:47:03	2023-11-07 10:47:04	1699325225BIqy.mp3	\N		1	2023-11-07 10:50:02	2023-11-07 10:50:02	35
1939	\N	\N	2	\N	2023-11-07 10:47:06	2023-11-07 10:47:06	1699325227ih9o.mp3	\N		1	2023-11-07 10:50:02	2023-11-07 10:50:02	35
1940	\N	\N	2	1	2023-11-07 10:47:07	2023-11-07 10:47:08	1699325229bAcb.mp3	\N		1	2023-11-07 10:50:02	2023-11-07 10:50:02	35
1941	\N	\N	2	1	2023-11-07 10:47:10	2023-11-07 10:47:11	16993252312nif.mp3	\N		1	2023-11-07 10:50:02	2023-11-07 10:50:02	35
1942	\N	\N	2	2	2023-11-07 10:47:13	2023-11-07 10:47:15	16993252357coy.mp3	\N		1	2023-11-07 10:50:02	2023-11-07 10:50:02	35
1943	\N	\N	2	2	2023-11-07 10:47:15	2023-11-07 10:47:17	1699325238aZQq.mp3	\N		1	2023-11-07 10:50:02	2023-11-07 10:50:02	35
1944	\N	\N	2	2	2023-11-07 10:47:17	2023-11-07 10:47:19	1699325240aNE9.mp3	\N		1	2023-11-07 10:50:02	2023-11-07 10:50:02	35
1945	\N	\N	2	2	2023-11-07 10:47:21	2023-11-07 10:47:23	16993252447q9M.mp3	\N		1	2023-11-07 10:50:02	2023-11-07 10:50:02	35
1946	\N	\N	2	\N	2023-11-07 10:52:49	2023-11-07 10:52:49	1699325570W1Aa.mp3	\N		1	2023-11-07 11:00:02	2023-11-07 11:00:02	35
1947	\N	\N	2	\N	2023-11-07 10:52:50	2023-11-07 10:52:50	1699325571hAvr.mp3	\N		1	2023-11-07 11:00:02	2023-11-07 11:00:02	35
1948	\N	\N	2	1	2023-11-07 10:52:52	2023-11-07 10:52:53	1699325574wZkN.mp3	\N		1	2023-11-07 11:00:02	2023-11-07 11:00:02	35
1949	\N	\N	2	1	2023-11-07 10:57:08	2023-11-07 10:57:09	1699325830teUO.mp3	\N		1	2023-11-07 11:00:02	2023-11-07 11:00:02	35
1950	\N	\N	2	589350	2023-10-31 15:52:18	2023-11-07 11:34:48	16993280925MUw.mp3	\N		1	2023-11-07 11:40:02	2023-11-07 11:40:02	35
1951	\N	\N	2	589558	2023-10-31 15:53:28	2023-11-07 11:39:26	16993283689yWQ.mp3	\N		1	2023-11-07 11:40:02	2023-11-07 11:40:02	35
1952	\N	\N	2	589720	2023-10-31 15:54:05	2023-11-07 11:42:45	1699328569bKMz.mp3	\N		1	2023-11-07 11:50:02	2023-11-07 11:50:02	35
1953	\N	\N	2	589995	2023-10-31 15:54:48	2023-11-07 11:48:03	16993288846EnM.mp3	\N		1	2023-11-07 11:50:02	2023-11-07 11:50:02	35
1954	\N	\N	2	590107	2023-10-31 15:55:35	2023-11-07 11:50:42	1699329045GnHm.mp3	\N		1	2023-11-07 12:00:02	2023-11-07 12:00:02	35
1955	\N	\N	2	1	2023-11-07 11:52:53	2023-11-07 11:52:54	1699329175aTHG.mp3	\N		1	2023-11-07 12:00:02	2023-11-07 12:00:02	35
1956	\N	\N	2	590386	2023-10-31 15:59:33	2023-11-07 11:59:19	1699329561N7a5.mp3	\N		1	2023-11-07 12:00:02	2023-11-07 12:00:02	35
1957	\N	\N	2	590707	2023-10-31 16:06:08	2023-11-07 12:11:15	16993302775QKh.mp3	\N		1	2023-11-07 12:20:02	2023-11-07 12:20:02	35
1958	\N	\N	2	590846	2023-10-31 16:06:29	2023-11-07 12:13:55	1699330437y1ST.mp3	\N		1	2023-11-07 12:20:02	2023-11-07 12:20:02	35
1959	\N	\N	2	590916	2023-10-31 16:06:38	2023-11-07 12:15:14	1699330518MksX.mp3	\N		1	2023-11-07 12:20:02	2023-11-07 12:20:02	35
1960	\N	\N	2	590764	2023-10-31 16:13:48	2023-11-07 12:19:52	1699330793k0Db.mp3	\N		1	2023-11-07 12:20:02	2023-11-07 12:20:02	35
1961	\N	\N	2	590839	2023-10-31 16:13:53	2023-11-07 12:21:12	1699330873nexp.mp3	\N		1	2023-11-07 12:30:02	2023-11-07 12:30:02	35
1962	\N	\N	2	590989	2023-10-31 16:14:02	2023-11-07 12:23:51	1699331033M8Ke.mp3	\N		1	2023-11-07 12:30:02	2023-11-07 12:30:02	35
1963	\N	\N	2	\N	2023-11-07 13:23:55	2023-11-07 13:23:55	1699334635EMMd.mp3	\N		1	2023-11-07 13:30:02	2023-11-07 13:30:02	35
1964	\N	\N	2	\N	2023-11-09 10:46:50	2023-11-09 10:46:50	16994980106YIg.mp3	\N		1	2023-11-09 10:50:02	2023-11-09 10:50:02	35
1965	\N	\N	2	\N	2023-11-09 10:46:51	2023-11-09 10:46:51	16994980129mcD.mp3	\N		1	2023-11-09 10:50:02	2023-11-09 10:50:02	35
1966	\N	\N	2	\N	2023-11-09 10:46:53	2023-11-09 10:46:53	16994980139hY0.mp3	\N		1	2023-11-09 10:50:02	2023-11-09 10:50:02	35
1967	\N	\N	2	\N	2023-11-09 10:46:54	2023-11-09 10:46:54	169949801590Ma.mp3	\N		1	2023-11-09 10:50:02	2023-11-09 10:50:02	35
1968	\N	\N	2	\N	2023-11-10 11:12:08	2023-11-10 11:12:08	1699585929D305.mp3	\N		1	2023-11-10 11:20:02	2023-11-10 11:20:02	35
1969	\N	\N	2	1	2023-11-10 11:12:10	2023-11-10 11:12:11	1699585931T2C2.mp3	\N		1	2023-11-10 11:20:02	2023-11-10 11:20:02	35
1970	\N	\N	2	\N	2023-11-10 11:12:13	2023-11-10 11:12:13	16995859348hfc.mp3	\N		1	2023-11-10 11:20:02	2023-11-10 11:20:02	35
1971	\N	\N	2	1	2023-11-10 11:12:40	2023-11-10 11:12:41	16995859610cCB.mp3	\N		1	2023-11-10 11:20:02	2023-11-10 11:20:02	35
1972	\N	\N	2	1	2023-11-10 11:12:43	2023-11-10 11:12:44	1699585969IkpH.mp3	\N		1	2023-11-10 11:20:02	2023-11-10 11:20:02	35
1973	\N	\N	2	\N	2023-11-10 11:12:46	2023-11-10 11:12:46	1699585969ZaXr.mp3	\N		1	2023-11-10 11:20:02	2023-11-10 11:20:02	35
1974	\N	\N	2	2	2023-11-10 12:18:19	2023-11-10 12:18:21	1699589902yMQd.mp3	\N		1	2023-11-10 12:20:02	2023-11-10 12:20:02	35
1975	\N	\N	2	1	2023-11-10 12:18:22	2023-11-10 12:18:23	1699589903kWqA.mp3	\N		1	2023-11-10 12:20:02	2023-11-10 12:20:02	35
1976	\N	\N	2	7	2023-11-10 12:18:25	2023-11-10 12:18:32	1699589913VXSd.mp3	\N		1	2023-11-10 12:20:02	2023-11-10 12:20:02	35
1977	\N	\N	2	7	2023-11-10 12:18:35	2023-11-10 12:18:42	16995899228yqf.mp3	\N		1	2023-11-10 12:20:02	2023-11-10 12:20:02	35
1978	\N	\N	2	6	2023-11-10 12:18:43	2023-11-10 12:18:49	1699589930P6dt.mp3	\N		1	2023-11-10 12:20:02	2023-11-10 12:20:02	35
1979	\N	\N	2	3	2023-11-10 12:18:51	2023-11-10 12:18:54	1699589935jXfR.mp3	\N		1	2023-11-10 12:20:02	2023-11-10 12:20:02	35
1980	\N	\N	2	\N	2023-11-10 12:18:58	2023-11-10 12:18:58	1699589939zjbd.mp3	\N		1	2023-11-10 12:20:02	2023-11-10 12:20:02	35
1981	\N	\N	2	5	2023-11-10 12:19:01	2023-11-10 12:19:06	169958994729Ch.mp3	\N		1	2023-11-10 12:20:02	2023-11-10 12:20:02	35
1982	\N	\N	2	\N	2023-11-10 12:19:19	2023-11-10 12:19:19	1699589960c0Zh.mp3	\N		1	2023-11-10 12:20:02	2023-11-10 12:20:02	35
1983	\N	\N	2	\N	2023-11-10 12:19:50	2023-11-10 12:19:50	1699589990v8qq.mp3	\N		1	2023-11-10 12:20:02	2023-11-10 12:20:02	35
1984	\N	\N	2	6	2023-11-10 12:19:51	2023-11-10 12:19:57	1699589998f7fJ.mp3	\N		1	2023-11-10 12:20:02	2023-11-10 12:20:02	35
1985	\N	\N	2	3	2023-11-10 12:19:58	2023-11-10 12:20:01	1699590002hjch.mp3	\N		1	2023-11-10 12:20:02	2023-11-10 12:20:02	35
1986	\N	\N	2	1	2023-11-10 12:20:03	2023-11-10 12:20:04	16995900046eyJ.mp3	\N		1	2023-11-10 12:30:02	2023-11-10 12:30:02	35
1987	\N	\N	2	\N	2023-11-10 12:24:43	2023-11-10 12:24:43	1699590283wUGB.mp3	\N		1	2023-11-10 12:30:02	2023-11-10 12:30:02	35
1988	\N	\N	2	1	2023-11-10 12:24:43	2023-11-10 12:24:44	169959028407Fy.mp3	\N		1	2023-11-10 12:30:02	2023-11-10 12:30:02	35
1989	\N	\N	2	1	2023-11-10 12:24:46	2023-11-10 12:24:47	1699590288zPvN.mp3	\N		1	2023-11-10 12:30:02	2023-11-10 12:30:02	35
1990	\N	\N	2	2	2023-11-10 12:24:49	2023-11-10 12:24:51	1699590292vgx5.mp3	\N		1	2023-11-10 12:30:02	2023-11-10 12:30:02	35
1991	\N	\N	2	7	2023-11-10 12:24:52	2023-11-10 12:24:59	1699590299JEF1.mp3	\N		1	2023-11-10 12:30:02	2023-11-10 12:30:02	35
1992	\N	\N	2	\N	2023-11-10 14:24:27	2023-11-10 14:24:27	1699597468hJkx.mp3	\N		1	2023-11-10 14:30:01	2023-11-10 14:30:01	35
1993	\N	\N	2	7	2023-11-10 14:29:28	2023-11-10 14:29:35	1699597776hAeN.mp3	\N		1	2023-11-10 14:30:01	2023-11-10 14:30:01	35
1994	\N	\N	2	\N	2023-11-10 14:30:08	2023-11-10 14:30:08	1699597809EXCH.mp3	\N		1	2023-11-10 14:40:02	2023-11-10 14:40:02	35
1995	\N	\N	2	\N	2023-11-10 14:30:10	2023-11-10 14:30:10	1699597811AnGe.mp3	\N		1	2023-11-10 14:40:02	2023-11-10 14:40:02	35
1996	\N	\N	2	\N	2023-11-10 14:30:12	2023-11-10 14:30:12	1699597812OMSe.mp3	\N		1	2023-11-10 14:40:02	2023-11-10 14:40:02	35
1997	\N	\N	2	3	2023-11-10 14:30:19	2023-11-10 14:30:22	16995978225iAc.mp3	\N		1	2023-11-10 14:40:02	2023-11-10 14:40:02	35
1998	\N	\N	2	2	2023-11-10 14:30:25	2023-11-10 14:30:27	1699597829Tcuz.mp3	\N		1	2023-11-10 14:40:02	2023-11-10 14:40:02	35
1999	\N	\N	2	1	2023-11-10 14:40:30	2023-11-10 14:40:31	1699598432rAkZ.mp3	\N		1	2023-11-10 14:50:02	2023-11-10 14:50:02	35
2000	\N	\N	2	\N	2023-11-10 14:41:00	2023-11-10 14:41:00	16995984618ZGD.mp3	\N		1	2023-11-10 14:50:02	2023-11-10 14:50:02	35
2001	\N	\N	2	\N	2023-11-10 14:41:06	2023-11-10 14:41:06	1699598467c0D6.mp3	\N		1	2023-11-10 14:50:02	2023-11-10 14:50:02	35
2002	\N	\N	2	\N	2023-11-10 14:41:06	2023-11-10 14:41:06	1699598467KZI8.mp3	\N		1	2023-11-10 14:50:02	2023-11-10 14:50:02	35
2003	\N	\N	2	\N	2023-11-10 14:54:09	2023-11-10 14:54:09	1699599249E9CH.mp3	\N		1	2023-11-10 15:00:02	2023-11-10 15:00:02	35
2004	\N	\N	2	\N	2023-11-10 15:19:49	2023-11-10 15:19:49	1699600790H1yv.mp3	\N		1	2023-11-10 15:20:01	2023-11-10 15:20:01	35
2005	\N	\N	2	4	2023-11-10 15:19:50	2023-11-10 15:19:54	1699600795wWng.mp3	\N		1	2023-11-10 15:20:01	2023-11-10 15:20:01	35
2006	\N	\N	2	2	2023-11-10 15:19:57	2023-11-10 15:19:59	1699600799C3s0.mp3	\N		1	2023-11-10 15:20:01	2023-11-10 15:20:01	35
2007	\N	\N	2	5	2023-11-10 15:44:03	2023-11-10 15:44:08	1699602248yuHI.mp3	\N		1	2023-11-10 15:50:02	2023-11-10 15:50:02	35
2008	\N	\N	2	1	2023-11-10 15:45:04	2023-11-10 15:45:05	1699602306tlOT.mp3	\N		1	2023-11-10 15:50:02	2023-11-10 15:50:02	35
2009	\N	\N	2	2	2023-11-10 16:05:09	2023-11-10 16:05:11	16996035125xT8.mp3	\N		1	2023-11-10 16:10:02	2023-11-10 16:10:02	35
2010	\N	\N	2	1	2023-11-10 16:10:47	2023-11-10 16:10:48	16996038496tK5.mp3	\N		1	2023-11-10 16:20:02	2023-11-10 16:20:02	35
2011	\N	\N	2	4	2023-11-10 16:11:42	2023-11-10 16:11:46	169960390739Hi.mp3	\N		1	2023-11-10 16:20:02	2023-11-10 16:20:02	35
2012	\N	\N	2	1	2023-11-10 16:22:16	2023-11-10 16:22:17	1699604538gByu.mp3	\N		1	2023-11-10 16:30:02	2023-11-10 16:30:02	35
2013	\N	\N	2	7	2023-11-10 16:22:20	2023-11-10 16:22:27	1699604548DjYj.mp3	\N		1	2023-11-10 16:30:02	2023-11-10 16:30:02	35
2014	\N	\N	2	\N	2023-11-10 16:22:37	2023-11-10 16:22:37	1699604558Qp0M.mp3	\N		1	2023-11-10 16:30:02	2023-11-10 16:30:02	35
2015	\N	\N	2	\N	2023-11-10 16:22:55	2023-11-10 16:22:55	1699604575QuCt.mp3	\N		1	2023-11-10 16:30:02	2023-11-10 16:30:02	35
2016	\N	\N	2	3	2023-11-10 16:22:57	2023-11-10 16:23:00	1699604580NirN.mp3	\N		1	2023-11-10 16:30:02	2023-11-10 16:30:02	35
2017	\N	\N	2	1	2023-11-10 16:23:35	2023-11-10 16:23:36	1699604617czf4.mp3	\N		1	2023-11-10 16:30:02	2023-11-10 16:30:02	35
2018	\N	\N	2	\N	2023-11-10 16:23:38	2023-11-10 16:23:38	1699604618F7Gu.mp3	\N		1	2023-11-10 16:30:02	2023-11-10 16:30:02	35
2019	\N	\N	2	\N	2023-11-10 16:25:46	2023-11-10 16:25:46	16996047474qZd.mp3	\N		1	2023-11-10 16:30:02	2023-11-10 16:30:02	35
2020	\N	\N	2	2	2023-11-10 16:26:11	2023-11-10 16:26:13	1699604774lU4h.mp3	\N		1	2023-11-10 16:30:02	2023-11-10 16:30:02	35
2021	\N	\N	2	2	2023-11-10 16:26:18	2023-11-10 16:26:20	1699604781zHUf.mp3	\N		1	2023-11-10 16:30:02	2023-11-10 16:30:02	35
2022	\N	\N	2	\N	2023-11-10 16:26:28	2023-11-10 16:26:28	1699604789x9mT.mp3	\N		1	2023-11-10 16:30:02	2023-11-10 16:30:02	35
2023	\N	\N	2	2	2023-11-10 16:26:33	2023-11-10 16:26:35	1699604795q6ot.mp3	\N		1	2023-11-10 16:30:02	2023-11-10 16:30:02	35
2024	\N	\N	2	1	2023-11-10 16:27:22	2023-11-10 16:27:23	16996048443UWM.mp3	\N		1	2023-11-10 16:30:02	2023-11-10 16:30:02	35
2025	\N	\N	2	3	2023-11-10 16:27:24	2023-11-10 16:27:27	1699604848vXZl.mp3	\N		1	2023-11-10 16:30:02	2023-11-10 16:30:02	35
2026	\N	\N	2	\N	2023-11-10 17:09:05	2023-11-10 17:09:05	1699607346j2Pq.mp3	\N		1	2023-11-10 17:10:02	2023-11-10 17:10:02	35
2027	\N	\N	2	3	2023-11-10 17:18:45	2023-11-10 17:18:48	1699607928F88T.mp3	\N		1	2023-11-10 17:20:02	2023-11-10 17:20:02	35
2028	\N	\N	2	2	2023-11-10 17:18:52	2023-11-10 17:18:54	1699607935dHeN.mp3	\N		1	2023-11-10 17:20:02	2023-11-10 17:20:02	35
2029	\N	\N	2	2	2023-11-10 17:18:55	2023-11-10 17:18:57	1699607938PKR8.mp3	\N		1	2023-11-10 17:20:02	2023-11-10 17:20:02	35
2030	\N	\N	2	2	2023-11-10 17:25:13	2023-11-10 17:25:15	1699608316Auqi.mp3	\N		1	2023-11-10 17:30:02	2023-11-10 17:30:02	35
2031	\N	\N	2	\N	2023-11-15 15:23:13	2023-11-15 15:23:13	1700032994BPmR.mp3	\N		1	2023-11-15 15:30:03	2023-11-15 15:30:03	35
2032	\N	\N	2	1	2023-11-15 15:31:39	2023-11-15 15:31:40	1700033501iIuz.mp3	\N		1	2023-11-15 15:40:03	2023-11-15 15:40:03	35
2033	\N	\N	2	5	2023-11-15 15:38:19	2023-11-15 15:38:24	1700033905EVBm.mp3	\N		1	2023-11-15 15:40:03	2023-11-15 15:40:03	35
2034	\N	\N	2	3	2023-11-15 15:38:29	2023-11-15 15:38:32	1700033913wymf.mp3	\N		1	2023-11-15 15:40:03	2023-11-15 15:40:03	35
2035	\N	\N	2	3	2023-11-15 15:39:15	2023-11-15 15:39:18	170003395949lg.mp3	\N		1	2023-11-15 15:40:03	2023-11-15 15:40:03	35
2036	\N	\N	2	3	2023-11-15 15:42:17	2023-11-15 15:42:20	1700034141xi50.mp3	\N		1	2023-11-15 15:50:02	2023-11-15 15:50:02	35
2037	\N	\N	2	2	2023-11-15 15:42:59	2023-11-15 15:43:01	17000341826qu1.mp3	\N		1	2023-11-15 15:50:02	2023-11-15 15:50:02	35
2038	\N	\N	2	2	2023-11-15 16:37:37	2023-11-15 16:37:39	1700037461edGp.mp3	\N		1	2023-11-15 16:40:02	2023-11-15 16:40:02	35
2039	\N	\N	2	2	2023-11-15 16:37:49	2023-11-15 16:37:51	1700037472Je8Y.mp3	\N		1	2023-11-15 16:40:02	2023-11-15 16:40:02	35
2040	\N	\N	2	2	2023-11-15 16:38:46	2023-11-15 16:38:48	1700037529WzdZ.mp3	\N		1	2023-11-15 16:40:02	2023-11-15 16:40:02	35
2041	\N	\N	2	4	2023-11-16 09:39:05	2023-11-16 09:39:09	1700098749lMwM.mp3	\N		1	2023-11-16 09:40:02	2023-11-16 09:40:02	35
2042	\N	\N	2	4	2023-11-16 09:39:20	2023-11-16 09:39:24	1700098765RWpf.mp3	\N		1	2023-11-16 09:40:02	2023-11-16 09:40:02	35
2043	\N	\N	2	1	2023-11-16 09:40:02	2023-11-16 09:40:03	170009880496iF.mp3	\N		1	2023-11-16 09:50:02	2023-11-16 09:50:02	35
2044	\N	\N	2	1	2023-11-16 10:51:16	2023-11-16 10:51:17	17001030784DC5.mp3	\N		1	2023-11-16 11:00:02	2023-11-16 11:00:02	35
2045	\N	\N	2	2	2023-11-16 10:51:18	2023-11-16 10:51:20	17001030819O1I.mp3	\N		1	2023-11-16 11:00:02	2023-11-16 11:00:02	35
2046	\N	\N	2	2	2023-11-16 10:51:43	2023-11-16 10:51:45	1700103105MArw.mp3	\N		1	2023-11-16 11:00:02	2023-11-16 11:00:02	35
2047	\N	\N	2	\N	2023-11-16 10:51:48	2023-11-16 10:51:48	1700103109PR6X.mp3	\N		1	2023-11-16 11:00:02	2023-11-16 11:00:02	35
2048	\N	\N	2	1	2023-11-16 10:51:56	2023-11-16 10:51:57	1700103117NbDo.mp3	\N		1	2023-11-16 11:00:02	2023-11-16 11:00:02	35
2049	\N	\N	2	1	2023-11-16 10:52:25	2023-11-16 10:52:26	17001031478gEd.mp3	\N		1	2023-11-16 11:00:02	2023-11-16 11:00:02	35
2050	\N	\N	2	8	2023-11-16 10:52:27	2023-11-16 10:52:35	1700103155sIbz.mp3	\N		1	2023-11-16 11:00:02	2023-11-16 11:00:02	35
2051	\N	\N	2	2	2023-11-16 10:52:52	2023-11-16 10:52:54	17001031754gb5.mp3	\N		1	2023-11-16 11:00:02	2023-11-16 11:00:02	35
2052	\N	\N	2	1	2023-11-16 10:53:18	2023-11-16 10:53:19	1700103200dcBC.mp3	\N		1	2023-11-16 11:00:02	2023-11-16 11:00:02	35
2053	\N	\N	2	1	2023-11-16 10:53:20	2023-11-16 10:53:21	170010320136Lg.mp3	\N		1	2023-11-16 11:00:02	2023-11-16 11:00:02	35
2054	\N	\N	2	1	2023-11-16 10:54:08	2023-11-16 10:54:09	170010324945xR.mp3	\N		1	2023-11-16 11:00:02	2023-11-16 11:00:02	35
2055	\N	\N	2	1	2023-11-16 10:54:42	2023-11-16 10:54:43	17001032842ag6.mp3	\N		1	2023-11-16 11:00:02	2023-11-16 11:00:02	35
2056	\N	\N	2	1	2023-11-16 10:55:12	2023-11-16 10:55:13	1700103314XLCL.mp3	\N		1	2023-11-16 11:00:02	2023-11-16 11:00:02	35
2057	\N	\N	2	1	2023-11-16 10:57:31	2023-11-16 10:57:32	1700103453fnuy.mp3	\N		1	2023-11-16 11:00:02	2023-11-16 11:00:02	35
2058	\N	\N	2	2	2023-11-16 11:04:57	2023-11-16 11:04:59	1700103899LdVQ.mp3	\N		1	2023-11-16 11:10:02	2023-11-16 11:10:02	35
2059	\N	\N	2	1	2023-11-16 11:09:25	2023-11-16 11:09:26	1700104167Swpt.mp3	\N		1	2023-11-16 11:10:02	2023-11-16 11:10:02	35
2060	\N	\N	2	1	2023-11-16 11:10:01	2023-11-16 11:10:02	1700104203cz4T.mp3	\N		1	2023-11-16 11:20:02	2023-11-16 11:20:02	35
2061	\N	\N	2	2	2023-11-16 11:15:11	2023-11-16 11:15:13	1700104514psFa.mp3	\N		1	2023-11-16 11:20:02	2023-11-16 11:20:02	35
2062	\N	\N	2	2	2023-11-16 11:30:22	2023-11-16 11:30:24	1700105424qzfz.mp3	\N		1	2023-11-16 11:40:02	2023-11-16 11:40:02	35
2063	\N	\N	2	\N	2023-11-17 13:00:36	2023-11-17 13:00:36	1700197236zcW3.mp3	\N		1	2023-11-17 13:10:01	2023-11-17 13:10:01	35
2064	\N	\N	2	\N	2023-11-17 13:01:00	2023-11-17 13:01:00	1700197262MQJA.mp3	\N		1	2023-11-17 13:10:01	2023-11-17 13:10:01	35
2065	\N	\N	2	\N	2023-11-17 13:01:01	2023-11-17 13:01:01	1700197262Z6IO.mp3	\N		1	2023-11-17 13:10:01	2023-11-17 13:10:01	35
2066	\N	\N	2	\N	2023-11-17 13:01:05	2023-11-17 13:01:05	17001972668YyC.mp3	\N		1	2023-11-17 13:10:01	2023-11-17 13:10:01	35
2067	\N	\N	2	3	2023-11-17 20:51:59	2023-11-17 20:52:02	1700225523HE4E.mp3	\N		1	2023-11-17 21:00:02	2023-11-17 21:00:02	35
2068	\N	\N	2	4	2023-11-17 20:52:24	2023-11-17 20:52:28	1700225548Z8hq.mp3	\N		1	2023-11-17 21:00:02	2023-11-17 21:00:02	35
2069	\N	\N	2	2	2023-11-18 17:43:51	2023-11-18 17:43:53	17003006341Nac.mp3	\N		1	2023-11-18 17:50:02	2023-11-18 17:50:02	35
2070	\N	\N	2	2	2023-11-18 17:58:28	2023-11-18 17:58:30	1700301511qOFG.mp3	\N		1	2023-11-18 18:00:02	2023-11-18 18:00:02	35
2071	\N	\N	2	2	2023-11-22 14:30:20	2023-11-22 14:30:22	17006346241DPE.mp3	\N		1	2023-11-22 14:40:03	2023-11-22 14:40:03	35
2072	\N	\N	2	\N	2023-11-22 14:30:24	2023-11-22 14:30:24	1700634625pdxx.mp3	\N		1	2023-11-22 14:40:03	2023-11-22 14:40:03	35
2073	\N	\N	2	\N	2023-11-22 14:30:38	2023-11-22 14:30:38	1700634639x266.mp3	\N		1	2023-11-22 14:40:03	2023-11-22 14:40:03	35
2074	\N	\N	2	1	2023-11-22 14:30:40	2023-11-22 14:30:41	17006346410GKO.mp3	\N		1	2023-11-22 14:40:03	2023-11-22 14:40:03	35
2075	\N	\N	2	2	2023-11-22 14:30:43	2023-11-22 14:30:45	1700634646vXPh.mp3	\N		1	2023-11-22 14:40:03	2023-11-22 14:40:03	35
2076	\N	\N	2	1	2023-11-22 14:30:46	2023-11-22 14:30:47	1700634648vhKu.mp3	\N		1	2023-11-22 14:40:03	2023-11-22 14:40:03	35
2077	\N	\N	2	\N	2023-11-22 14:32:04	2023-11-22 14:32:04	1700634725jEn2.mp3	\N		1	2023-11-22 14:40:03	2023-11-22 14:40:03	35
2078	\N	\N	2	1	2023-11-22 14:32:22	2023-11-22 14:32:23	1700634744GjTD.mp3	\N		1	2023-11-22 14:40:03	2023-11-22 14:40:03	35
2079	\N	\N	2	1	2023-11-22 14:32:36	2023-11-22 14:32:37	1700634758g38Y.mp3	\N		1	2023-11-22 14:40:03	2023-11-22 14:40:03	35
2080	\N	\N	2	1	2023-11-22 14:38:21	2023-11-22 14:38:22	17006351039OYM.mp3	\N		1	2023-11-22 14:40:03	2023-11-22 14:40:03	35
2081	\N	\N	2	2	2023-11-22 15:27:04	2023-11-22 15:27:06	170063802777ld.mp3	\N		1	2023-11-22 15:30:02	2023-11-22 15:30:02	35
2082	\N	\N	2	2	2023-11-22 15:27:56	2023-11-22 15:27:58	17006380796QQH.mp3	\N		1	2023-11-22 15:30:02	2023-11-22 15:30:02	35
2083	\N	\N	2	2	2023-11-22 15:28:07	2023-11-22 15:28:09	1700638090qFTB.mp3	\N		1	2023-11-22 15:30:02	2023-11-22 15:30:02	35
2084	\N	\N	2	1	2023-11-22 15:28:12	2023-11-22 15:28:13	17006380945Dhi.mp3	\N		1	2023-11-22 15:30:02	2023-11-22 15:30:02	35
2085	\N	\N	2	3	2023-11-22 15:28:14	2023-11-22 15:28:17	1700638098S2q6.mp3	\N		1	2023-11-22 15:30:02	2023-11-22 15:30:02	35
2086	\N	\N	2	2	2023-11-22 15:28:19	2023-11-22 15:28:21	1700638102CwIQ.mp3	\N		1	2023-11-22 15:30:02	2023-11-22 15:30:02	35
2087	\N	\N	2	2	2023-11-22 15:28:22	2023-11-22 15:28:24	1700638104bCkk.mp3	\N		1	2023-11-22 15:30:02	2023-11-22 15:30:02	35
2088	\N	\N	2	4	2023-11-22 16:06:37	2023-11-22 16:06:41	1700640401J0FJ.mp3	\N		1	2023-11-22 16:10:02	2023-11-22 16:10:02	35
2089	\N	\N	2	3	2023-11-22 16:06:45	2023-11-22 16:06:48	1700640409bN9W.mp3	\N		1	2023-11-22 16:10:02	2023-11-22 16:10:02	35
2090	\N	\N	2	\N	2023-11-22 19:29:51	2023-11-22 19:29:51	17006525927E81.mp3	\N		1	2023-11-22 19:30:02	2023-11-22 19:30:02	35
2091	\N	\N	2	2	2023-11-23 11:08:35	2023-11-23 11:08:37	1700708917ba0s.mp3	\N		1	2023-11-23 11:10:02	2023-11-23 11:10:02	35
2092	\N	\N	2	\N	2023-11-23 15:29:43	2023-11-23 15:29:43	1700724583LlWE.mp3	\N		1	2023-11-23 15:30:02	2023-11-23 15:30:02	35
2093	\N	\N	2	1	2023-11-23 15:29:45	2023-11-23 15:29:46	1700724587IFFZ.mp3	\N		1	2023-11-23 15:30:02	2023-11-23 15:30:02	35
2094	\N	\N	2	1	2023-11-23 15:29:47	2023-11-23 15:29:48	1700724589IEjH.mp3	\N		1	2023-11-23 15:30:02	2023-11-23 15:30:02	35
2095	\N	\N	2	995	2023-11-23 15:29:31	2023-11-23 15:46:06	1700725569PitW.mp3	\N		1	2023-11-23 15:50:02	2023-11-23 15:50:02	35
2096	\N	\N	2	1	2023-11-24 11:22:44	2023-11-24 11:22:45	1700796166FvbZ.mp3	\N		1	2023-11-24 11:30:02	2023-11-24 11:30:02	35
2097	\N	\N	2	2	2023-11-24 11:22:53	2023-11-24 11:22:55	170079617520Z2.mp3	\N		1	2023-11-24 11:30:02	2023-11-24 11:30:02	35
2098	\N	\N	2	1	2023-11-24 11:22:59	2023-11-24 11:23:00	1700796181uP7X.mp3	\N		1	2023-11-24 11:30:02	2023-11-24 11:30:02	35
2099	\N	\N	2	1	2023-11-24 11:23:01	2023-11-24 11:23:02	1700796183VugU.mp3	\N		1	2023-11-24 11:30:02	2023-11-24 11:30:02	35
2100	\N	\N	2	1	2023-11-24 11:23:03	2023-11-24 11:23:04	1700796185Nw67.mp3	\N		1	2023-11-24 11:30:02	2023-11-24 11:30:02	35
2101	\N	\N	2	2	2023-11-24 11:23:05	2023-11-24 11:23:07	1700796187kRqV.mp3	\N		1	2023-11-24 11:30:02	2023-11-24 11:30:02	35
2102	\N	\N	2	1	2023-11-24 11:23:08	2023-11-24 11:23:09	1700796189r83r.mp3	\N		1	2023-11-24 11:30:02	2023-11-24 11:30:02	35
2103	\N	\N	2	\N	2023-11-24 11:23:10	2023-11-24 11:23:10	1700796191GhDN.mp3	\N		1	2023-11-24 11:30:02	2023-11-24 11:30:02	35
2104	\N	\N	2	\N	2023-11-24 11:23:11	2023-11-24 11:23:11	1700796192h5EG.mp3	\N		1	2023-11-24 11:30:02	2023-11-24 11:30:02	35
2105	\N	\N	2	\N	2023-11-24 11:23:12	2023-11-24 11:23:12	1700796193QEUL.mp3	\N		1	2023-11-24 11:30:02	2023-11-24 11:30:02	35
2106	\N	\N	2	3	2023-11-24 12:03:19	2023-11-24 12:03:22	1700798603bYad.mp3	\N		1	2023-11-24 12:10:02	2023-11-24 12:10:02	35
2107	\N	\N	2	2	2023-11-24 12:03:24	2023-11-24 12:03:26	1700798607qWWF.mp3	\N		1	2023-11-24 12:10:02	2023-11-24 12:10:02	35
2108	\N	\N	2	\N	2023-11-24 12:03:27	2023-11-24 12:03:27	1700798608qvru.mp3	\N		1	2023-11-24 12:10:02	2023-11-24 12:10:02	35
2109	\N	\N	2	2	2023-11-24 12:03:28	2023-11-24 12:03:30	1700798610hjSW.mp3	\N		1	2023-11-24 12:10:02	2023-11-24 12:10:02	35
2110	\N	\N	2	2	2023-11-24 12:03:31	2023-11-24 12:03:33	1700798613UNbR.mp3	\N		1	2023-11-24 12:10:02	2023-11-24 12:10:02	35
2111	\N	\N	2	2	2023-11-24 12:03:34	2023-11-24 12:03:36	1700798617IhBi.mp3	\N		1	2023-11-24 12:10:02	2023-11-24 12:10:02	35
2112	\N	\N	2	1	2023-11-24 12:03:37	2023-11-24 12:03:38	1700798619KZrp.mp3	\N		1	2023-11-24 12:10:02	2023-11-24 12:10:02	35
2113	\N	\N	2	1	2023-11-24 12:04:00	2023-11-24 12:04:01	1700798642prpK.mp3	\N		1	2023-11-24 12:10:02	2023-11-24 12:10:02	35
2114	\N	\N	2	2	2023-11-24 12:04:02	2023-11-24 12:04:04	1700798644V136.mp3	\N		1	2023-11-24 12:10:02	2023-11-24 12:10:02	35
2115	\N	\N	2	1	2023-11-24 12:04:05	2023-11-24 12:04:06	17007986471axH.mp3	\N		1	2023-11-24 12:10:02	2023-11-24 12:10:02	35
2116	\N	\N	2	1	2023-11-24 12:04:08	2023-11-24 12:04:09	1700798649ZfUt.mp3	\N		1	2023-11-24 12:10:02	2023-11-24 12:10:02	35
2117	\N	\N	2	1	2023-11-24 12:04:14	2023-11-24 12:04:15	1700798655x3Hq.mp3	\N		1	2023-11-24 12:10:02	2023-11-24 12:10:02	35
2118	\N	\N	2	1	2023-11-24 12:04:16	2023-11-24 12:04:17	1700798658En9f.mp3	\N		1	2023-11-24 12:10:02	2023-11-24 12:10:02	35
2119	\N	\N	2	2	2023-11-24 12:04:18	2023-11-24 12:04:20	1700798661088v.mp3	\N		1	2023-11-24 12:10:02	2023-11-24 12:10:02	35
2120	\N	\N	2	2	2023-11-24 12:04:21	2023-11-24 12:04:23	1700798664n1i5.mp3	\N		1	2023-11-24 12:10:02	2023-11-24 12:10:02	35
2121	\N	\N	2	\N	2023-11-24 12:04:24	2023-11-24 12:04:24	1700798665LlBz.mp3	\N		1	2023-11-24 12:10:02	2023-11-24 12:10:02	35
2122	\N	\N	2	1	2023-11-24 12:04:33	2023-11-24 12:04:34	1700798674Lyqt.mp3	\N		1	2023-11-24 12:10:02	2023-11-24 12:10:02	35
2123	\N	\N	2	2	2023-11-24 12:04:50	2023-11-24 12:04:52	1700798692B6bI.mp3	\N		1	2023-11-24 12:10:02	2023-11-24 12:10:02	35
2124	\N	\N	2	\N	2023-11-24 12:05:12	2023-11-24 12:05:12	1700798713Uagt.mp3	\N		1	2023-11-24 12:10:02	2023-11-24 12:10:02	35
2125	\N	\N	2	2	2023-11-24 12:05:16	2023-11-24 12:05:18	170079871967t3.mp3	\N		1	2023-11-24 12:10:02	2023-11-24 12:10:02	35
2126	\N	\N	2	4	2023-11-24 12:05:20	2023-11-24 12:05:24	1700798725NSCM.mp3	\N		1	2023-11-24 12:10:02	2023-11-24 12:10:02	35
2127	\N	\N	2	1	2023-11-24 12:05:25	2023-11-24 12:05:26	1700798727i1YJ.mp3	\N		1	2023-11-24 12:10:02	2023-11-24 12:10:02	35
2128	\N	\N	2	2	2023-11-24 15:28:10	2023-11-24 15:28:12	1700810892p7jn.mp3	\N		1	2023-11-24 15:30:02	2023-11-24 15:30:02	35
2129	\N	\N	2	1	2023-11-24 16:08:03	2023-11-24 16:08:04	1700813285F5cZ.mp3	\N		1	2023-11-24 16:10:02	2023-11-24 16:10:02	35
2130	\N	\N	2	1	2023-11-24 16:08:05	2023-11-24 16:08:06	1700813287veDp.mp3	\N		1	2023-11-24 16:10:02	2023-11-24 16:10:02	35
2131	\N	\N	2	1	2023-11-24 16:08:12	2023-11-24 16:08:13	1700813294YUj5.mp3	\N		1	2023-11-24 16:10:02	2023-11-24 16:10:02	35
2132	\N	\N	2	1	2023-11-24 16:09:45	2023-11-24 16:09:46	1700813387qFDQ.mp3	\N		1	2023-11-24 16:10:02	2023-11-24 16:10:02	35
2133	\N	\N	2	2	2023-11-24 16:10:11	2023-11-24 16:10:13	1700813414vZzs.mp3	\N		1	2023-11-24 16:20:02	2023-11-24 16:20:02	35
2134	\N	\N	2	2	2023-11-24 17:54:41	2023-11-24 17:54:43	1700819684Hc1M.mp3	\N		1	2023-11-24 18:00:02	2023-11-24 18:00:02	35
2135	\N	\N	2	62	2023-11-27 13:24:09	2023-11-27 13:25:11	1701062712Lbk1.mp3	\N		1	2023-11-27 13:30:03	2023-11-27 13:30:03	35
2136	\N	\N	2	3	2023-11-27 13:25:11	2023-11-27 13:25:14	1701062715pMb2.mp3	\N		1	2023-11-27 13:30:03	2023-11-27 13:30:03	35
2137	\N	\N	2	\N	2023-11-27 13:25:14	2023-11-27 13:25:14	17010627166JRA.mp3	\N		1	2023-11-27 13:30:03	2023-11-27 13:30:03	35
2138	\N	\N	2	\N	2023-11-27 13:25:14	2023-11-27 13:25:14	1701062716qxe1.mp3	\N		1	2023-11-27 13:30:03	2023-11-27 13:30:03	35
2139	\N	\N	2	\N	2023-11-27 13:25:15	2023-11-27 13:25:15	1701062716XalF.mp3	\N		1	2023-11-27 13:30:03	2023-11-27 13:30:03	35
2140	\N	\N	2	1	2023-11-27 13:25:16	2023-11-27 13:25:17	1701062718GmSa.mp3	\N		1	2023-11-27 13:30:03	2023-11-27 13:30:03	35
2141	\N	\N	2	\N	2023-11-27 13:25:17	2023-11-27 13:25:17	1701062718xow7.mp3	\N		1	2023-11-27 13:30:03	2023-11-27 13:30:03	35
2142	\N	\N	2	\N	2023-11-27 13:25:17	2023-11-27 13:25:17	1701062718LX8I.mp3	\N		1	2023-11-27 13:30:03	2023-11-27 13:30:03	35
2143	\N	\N	2	1	2023-11-27 13:25:17	2023-11-27 13:25:18	1701062719fFIg.mp3	\N		1	2023-11-27 13:30:03	2023-11-27 13:30:03	35
2144	\N	\N	2	\N	2023-11-27 13:25:19	2023-11-27 13:25:19	1701062722gPtj.mp3	\N		1	2023-11-27 13:30:03	2023-11-27 13:30:03	35
2145	\N	\N	2	\N	2023-11-27 13:25:22	2023-11-27 13:25:22	1701062724riKv.mp3	\N		1	2023-11-27 13:30:03	2023-11-27 13:30:03	35
2146	\N	\N	2	30	2023-11-27 13:27:53	2023-11-27 13:28:23	1701062904Lco1.mp3	\N		1	2023-11-27 13:30:03	2023-11-27 13:30:03	35
2147	\N	\N	2	\N	2023-11-27 13:28:24	2023-11-27 13:28:24	17010629046uaW.mp3	\N		1	2023-11-27 13:30:03	2023-11-27 13:30:03	35
2148	\N	\N	2	\N	2023-11-27 13:28:24	2023-11-27 13:28:24	1701062904Vcu3.mp3	\N		1	2023-11-27 13:30:03	2023-11-27 13:30:03	35
2149	\N	\N	2	\N	2023-11-27 13:28:24	2023-11-27 13:28:24	1701062907t0TK.mp3	\N		1	2023-11-27 13:30:03	2023-11-27 13:30:03	35
2150	\N	\N	2	1	2023-11-27 13:28:54	2023-11-27 13:28:55	1701062936gQgE.mp3	\N		1	2023-11-27 13:30:03	2023-11-27 13:30:03	35
2151	\N	\N	2	1	2023-11-27 13:28:56	2023-11-27 13:28:57	1701062938oaOa.mp3	\N		1	2023-11-27 13:30:03	2023-11-27 13:30:03	35
2152	\N	\N	2	1	2023-11-27 13:28:57	2023-11-27 13:28:58	1701062938CTTG.mp3	\N		1	2023-11-27 13:30:03	2023-11-27 13:30:03	35
2153	\N	\N	2	\N	2023-11-27 13:29:03	2023-11-27 13:29:03	1701062945pTI4.mp3	\N		1	2023-11-27 13:30:03	2023-11-27 13:30:03	35
2154	\N	\N	2	41	2023-11-27 13:29:14	2023-11-27 13:29:55	1701062996nfEn.mp3	\N		1	2023-11-27 13:30:03	2023-11-27 13:30:03	35
2155	\N	\N	2	\N	2023-11-27 13:29:55	2023-11-27 13:29:55	1701062997DiSM.mp3	\N		1	2023-11-27 13:30:03	2023-11-27 13:30:03	35
2156	\N	\N	2	3	2023-11-27 13:29:55	2023-11-27 13:29:58	1701062999qyyg.mp3	\N		1	2023-11-27 13:30:03	2023-11-27 13:30:03	35
2157	\N	\N	2	9	2023-11-27 13:29:58	2023-11-27 13:30:07	1701063011aLgY.mp3	\N		1	2023-11-27 13:40:02	2023-11-27 13:40:02	35
2158	\N	\N	2	2	2023-11-27 13:30:11	2023-11-27 13:30:13	1701063014f9JB.mp3	\N		1	2023-11-27 13:40:02	2023-11-27 13:40:02	35
2159	\N	\N	2	97	2023-11-27 13:31:54	2023-11-27 13:33:31	1701063212T5Ht.mp3	\N		1	2023-11-27 13:40:02	2023-11-27 13:40:02	35
2160	\N	\N	2	\N	2023-11-27 13:33:31	2023-11-27 13:33:31	1701063213usNU.mp3	\N		1	2023-11-27 13:40:02	2023-11-27 13:40:02	35
2161	\N	\N	2	\N	2023-11-27 13:33:38	2023-11-27 13:33:38	1701063220djFB.mp3	\N		1	2023-11-27 13:40:02	2023-11-27 13:40:02	35
2162	\N	\N	2	8	2023-11-27 13:33:31	2023-11-27 13:33:39	1701063220wg6M.mp3	\N		1	2023-11-27 13:40:02	2023-11-27 13:40:02	35
2163	\N	\N	2	\N	2023-11-27 13:33:39	2023-11-27 13:33:39	1701063220tNrf.mp3	\N		1	2023-11-27 13:40:02	2023-11-27 13:40:02	35
2164	\N	\N	2	\N	2023-11-27 13:33:39	2023-11-27 13:33:39	1701063277HfTp.mp3	\N		1	2023-11-27 13:40:02	2023-11-27 13:40:02	35
2165	\N	\N	2	\N	2023-11-27 13:34:36	2023-11-27 13:34:36	1701063278cvmn.mp3	\N		1	2023-11-27 13:40:02	2023-11-27 13:40:02	35
2166	\N	\N	2	1	2023-11-27 13:34:36	2023-11-27 13:34:37	1701063278chDt.mp3	\N		1	2023-11-27 13:40:02	2023-11-27 13:40:02	35
2167	\N	\N	2	1	2023-11-27 13:34:37	2023-11-27 13:34:38	1701063279F9K5.mp3	\N		1	2023-11-27 13:40:02	2023-11-27 13:40:02	35
2168	\N	\N	2	\N	2023-11-27 13:34:38	2023-11-27 13:34:38	1701063280FKzY.mp3	\N		1	2023-11-27 13:40:02	2023-11-27 13:40:02	35
2169	\N	\N	2	2	2023-11-27 13:34:38	2023-11-27 13:34:40	17010632821oWP.mp3	\N		1	2023-11-27 13:40:02	2023-11-27 13:40:02	35
2170	\N	\N	2	\N	2023-11-27 13:34:41	2023-11-27 13:34:41	1701063283w1b6.mp3	\N		1	2023-11-27 13:40:02	2023-11-27 13:40:02	35
2171	\N	\N	2	\N	2023-11-27 13:34:48	2023-11-27 13:34:48	1701063290PatI.mp3	\N		1	2023-11-27 13:40:02	2023-11-27 13:40:02	35
2172	\N	\N	2	4	2023-11-27 13:35:44	2023-11-27 13:35:48	1701063350Kqeb.mp3	\N		1	2023-11-27 13:40:02	2023-11-27 13:40:02	35
2173	\N	\N	2	31	2023-11-27 13:35:49	2023-11-27 13:36:20	1701063380loZG.mp3	\N		1	2023-11-27 13:40:02	2023-11-27 13:40:02	35
2174	\N	\N	2	2	2023-11-27 13:36:20	2023-11-27 13:36:22	1701063384J5LG.mp3	\N		1	2023-11-27 13:40:02	2023-11-27 13:40:02	35
2175	\N	\N	2	3	2023-11-27 13:36:23	2023-11-27 13:36:26	1701063388YShX.mp3	\N		1	2023-11-27 13:40:02	2023-11-27 13:40:02	35
2176	\N	\N	2	4	2023-11-27 13:36:27	2023-11-27 13:36:31	170106339383JT.mp3	\N		1	2023-11-27 13:40:02	2023-11-27 13:40:02	35
2177	\N	\N	2	1	2023-11-27 13:36:32	2023-11-27 13:36:33	1701063395jGju.mp3	\N		1	2023-11-27 13:40:02	2023-11-27 13:40:02	35
2178	\N	\N	2	1	2023-11-27 13:36:33	2023-11-27 13:36:34	17010633959gpc.mp3	\N		1	2023-11-27 13:40:02	2023-11-27 13:40:02	35
2179	\N	\N	2	1	2023-11-27 13:36:35	2023-11-27 13:36:36	1701063397nF1I.mp3	\N		1	2023-11-27 13:40:02	2023-11-27 13:40:02	35
2180	\N	\N	2	\N	2023-11-27 13:36:37	2023-11-27 13:36:37	1701063398ZRNT.mp3	\N		1	2023-11-27 13:40:02	2023-11-27 13:40:02	35
2181	\N	\N	2	13	2023-11-27 13:37:30	2023-11-27 13:37:43	1701063464jUpz.mp3	\N		1	2023-11-27 13:40:02	2023-11-27 13:40:02	35
2182	\N	\N	2	\N	2023-11-27 13:37:43	2023-11-27 13:37:43	1701063465p1kX.mp3	\N		1	2023-11-27 13:40:02	2023-11-27 13:40:02	35
2183	\N	\N	2	1	2023-11-27 13:37:44	2023-11-27 13:37:45	1701063466Uaip.mp3	\N		1	2023-11-27 13:40:02	2023-11-27 13:40:02	35
2184	\N	\N	2	1	2023-11-27 13:37:46	2023-11-27 13:37:47	1701063469zBN6.mp3	\N		1	2023-11-27 13:40:02	2023-11-27 13:40:02	35
2185	\N	\N	2	1	2023-11-27 13:37:48	2023-11-27 13:37:49	1701063470lbkd.mp3	\N		1	2023-11-27 13:40:02	2023-11-27 13:40:02	35
2186	\N	\N	2	4	2023-11-27 13:37:48	2023-11-27 13:37:52	1701063474lJaq.mp3	\N		1	2023-11-27 13:40:02	2023-11-27 13:40:02	35
2187	\N	\N	2	1	2023-11-27 13:37:53	2023-11-27 13:37:54	17010634762Idz.mp3	\N		1	2023-11-27 13:40:02	2023-11-27 13:40:02	35
2188	\N	\N	2	1	2023-11-27 13:37:54	2023-11-27 13:37:55	17010634768nDa.mp3	\N		1	2023-11-27 13:40:02	2023-11-27 13:40:02	35
2189	\N	\N	2	\N	2023-11-27 13:37:55	2023-11-27 13:37:55	1701063477Dafo.mp3	\N		1	2023-11-27 13:40:02	2023-11-27 13:40:02	35
2190	\N	\N	2	7	2023-11-27 13:37:56	2023-11-27 13:38:03	1701063484HZpR.mp3	\N		1	2023-11-27 13:40:02	2023-11-27 13:40:02	35
2191	\N	\N	2	8	2023-11-27 13:38:03	2023-11-27 13:38:11	1701063493i2Me.mp3	\N		1	2023-11-27 13:40:02	2023-11-27 13:40:02	35
2192	\N	\N	2	36	2023-11-27 13:38:11	2023-11-27 13:38:47	1701063528qFen.mp3	\N		1	2023-11-27 13:40:02	2023-11-27 13:40:02	35
2193	\N	\N	2	\N	2023-11-27 13:38:48	2023-11-27 13:38:48	1701063529EMg0.mp3	\N		1	2023-11-27 13:40:02	2023-11-27 13:40:02	35
2194	\N	\N	2	4	2023-11-27 13:41:04	2023-11-27 13:41:08	1701063672lrvY.mp3	\N		1	2023-11-27 13:50:02	2023-11-27 13:50:02	35
2195	\N	\N	2	1	2023-11-27 13:43:25	2023-11-27 13:43:26	1701063809jAD6.mp3	\N		1	2023-11-27 13:50:02	2023-11-27 13:50:02	35
2196	\N	\N	2	2	2023-11-27 13:45:36	2023-11-27 13:45:38	1701063939M0Ro.mp3	\N		1	2023-11-27 13:50:02	2023-11-27 13:50:02	35
2197	\N	\N	2	\N	2023-11-27 13:45:38	2023-11-27 13:45:38	1701063939uZaE.mp3	\N		1	2023-11-27 13:50:02	2023-11-27 13:50:02	35
2198	\N	\N	2	\N	2023-11-27 13:45:39	2023-11-27 13:45:39	1701063939OJSM.mp3	\N		1	2023-11-27 13:50:02	2023-11-27 13:50:02	35
2199	\N	\N	2	\N	2023-11-27 13:45:39	2023-11-27 13:45:39	1701063940uoZC.mp3	\N		1	2023-11-27 13:50:02	2023-11-27 13:50:02	35
2200	\N	\N	2	\N	2023-11-27 13:45:40	2023-11-27 13:45:40	1701063941oSN0.mp3	\N		1	2023-11-27 13:50:02	2023-11-27 13:50:02	35
2201	\N	\N	2	\N	2023-11-27 13:45:40	2023-11-27 13:45:40	1701063941Susq.mp3	\N		1	2023-11-27 13:50:02	2023-11-27 13:50:02	35
2202	\N	\N	2	\N	2023-11-27 13:45:41	2023-11-27 13:45:41	1701063948q7vU.mp3	\N		1	2023-11-27 13:50:02	2023-11-27 13:50:02	35
2203	\N	\N	2	\N	2023-11-27 13:45:48	2023-11-27 13:45:48	1701063955xynv.mp3	\N		1	2023-11-27 13:50:02	2023-11-27 13:50:02	35
2663	\N	\N	2	\N	2023-12-12 13:15:07	2023-12-12 13:15:07	1702358108QzmF.mp3	\N		1	2023-12-12 13:20:02	2023-12-12 13:20:02	35
2204	\N	\N	2	9	2023-11-27 13:46:42	2023-11-27 13:46:51	1701064012291t.mp3	\N		1	2023-11-27 13:50:02	2023-11-27 13:50:02	35
2205	\N	\N	2	9	2023-11-27 13:46:51	2023-11-27 13:47:00	1701064022eSPe.mp3	\N		1	2023-11-27 13:50:02	2023-11-27 13:50:02	35
2206	\N	\N	2	1	2023-11-27 13:47:21	2023-11-27 13:47:22	1701064043EQkl.mp3	\N		1	2023-11-27 13:50:02	2023-11-27 13:50:02	35
2207	\N	\N	2	\N	2023-11-27 13:47:23	2023-11-27 13:47:23	1701064045i5Ew.mp3	\N		1	2023-11-27 13:50:02	2023-11-27 13:50:02	35
2208	\N	\N	2	3	2023-11-27 13:47:24	2023-11-27 13:47:27	1701064048ds4m.mp3	\N		1	2023-11-27 13:50:02	2023-11-27 13:50:02	35
2209	\N	\N	2	\N	2023-11-27 13:47:27	2023-11-27 13:47:27	1701064048E8gm.mp3	\N		1	2023-11-27 13:50:02	2023-11-27 13:50:02	35
2210	\N	\N	2	3	2023-11-27 13:47:27	2023-11-27 13:47:30	1701064051VIUy.mp3	\N		1	2023-11-27 13:50:02	2023-11-27 13:50:02	35
2211	\N	\N	2	1	2023-11-27 13:47:30	2023-11-27 13:47:31	1701064052rxw6.mp3	\N		1	2023-11-27 13:50:02	2023-11-27 13:50:02	35
2212	\N	\N	2	3	2023-11-27 13:47:31	2023-11-27 13:47:34	1701064055ECFI.mp3	\N		1	2023-11-27 13:50:02	2023-11-27 13:50:02	35
2213	\N	\N	2	1	2023-11-27 13:47:34	2023-11-27 13:47:35	17010640574PHX.mp3	\N		1	2023-11-27 13:50:02	2023-11-27 13:50:02	35
2214	\N	\N	2	\N	2023-11-27 13:47:49	2023-11-27 13:47:49	1701064071TpmT.mp3	\N		1	2023-11-27 13:50:02	2023-11-27 13:50:02	35
2215	\N	\N	2	2	2023-11-27 13:47:50	2023-11-27 13:47:52	1701064073N4lH.mp3	\N		1	2023-11-27 13:50:02	2023-11-27 13:50:02	35
2216	\N	\N	2	\N	2023-11-27 13:47:52	2023-11-27 13:47:52	1701064073NCBR.mp3	\N		1	2023-11-27 13:50:02	2023-11-27 13:50:02	35
2217	\N	\N	2	\N	2023-11-27 13:47:52	2023-11-27 13:47:52	1701064074A27a.mp3	\N		1	2023-11-27 13:50:02	2023-11-27 13:50:02	35
2218	\N	\N	2	2	2023-11-27 13:48:32	2023-11-27 13:48:34	1701064115I0to.mp3	\N		1	2023-11-27 13:50:02	2023-11-27 13:50:02	35
2219	\N	\N	2	\N	2023-11-27 13:48:34	2023-11-27 13:48:34	1701064115BqrH.mp3	\N		1	2023-11-27 13:50:02	2023-11-27 13:50:02	35
2220	\N	\N	2	\N	2023-11-27 13:48:34	2023-11-27 13:48:34	1701064116kz0P.mp3	\N		1	2023-11-27 13:50:02	2023-11-27 13:50:02	35
2221	\N	\N	2	\N	2023-11-27 13:48:36	2023-11-27 13:48:36	1701064116iCrp.mp3	\N		1	2023-11-27 13:50:02	2023-11-27 13:50:02	35
2222	\N	\N	2	\N	2023-11-27 13:48:36	2023-11-27 13:48:36	1701064117DCNd.mp3	\N		1	2023-11-27 13:50:02	2023-11-27 13:50:02	35
2223	\N	\N	2	\N	2023-11-27 13:48:36	2023-11-27 13:48:36	1701064118BZq4.mp3	\N		1	2023-11-27 13:50:02	2023-11-27 13:50:02	35
2224	\N	\N	2	1	2023-11-27 13:48:37	2023-11-27 13:48:38	17010641206o5G.mp3	\N		1	2023-11-27 13:50:02	2023-11-27 13:50:02	35
2225	\N	\N	2	\N	2023-11-27 13:48:38	2023-11-27 13:48:38	1701064122cTDf.mp3	\N		1	2023-11-27 13:50:02	2023-11-27 13:50:02	35
2226	\N	\N	2	\N	2023-11-27 13:49:42	2023-11-27 13:49:42	1701064183321W.mp3	\N		1	2023-11-27 13:50:02	2023-11-27 13:50:02	35
2227	\N	\N	2	1	2023-11-27 16:50:43	2023-11-27 16:50:44	1701075045TEDk.mp3	\N		1	2023-11-27 17:00:02	2023-11-27 17:00:02	35
2228	\N	\N	2	1	2023-11-27 16:50:46	2023-11-27 16:50:47	1701075048QNS5.mp3	\N		1	2023-11-27 17:00:02	2023-11-27 17:00:02	35
2229	\N	\N	2	2	2023-11-27 16:51:13	2023-11-27 16:51:15	1701075076siVk.mp3	\N		1	2023-11-27 17:00:02	2023-11-27 17:00:02	35
2230	\N	\N	2	1	2023-11-27 16:51:21	2023-11-27 16:51:22	1701075083wQMD.mp3	\N		1	2023-11-27 17:00:02	2023-11-27 17:00:02	35
2231	\N	\N	2	\N	2023-11-27 16:51:25	2023-11-27 16:51:25	1701075086o4wM.mp3	\N		1	2023-11-27 17:00:02	2023-11-27 17:00:02	35
2232	\N	\N	2	9	2023-11-27 16:51:27	2023-11-27 16:51:36	1701075096Q39j.mp3	\N		1	2023-11-27 17:00:02	2023-11-27 17:00:02	35
2233	\N	\N	2	5	2023-11-27 16:51:45	2023-11-27 16:51:50	1701075110jfUE.mp3	\N		1	2023-11-27 17:00:02	2023-11-27 17:00:02	35
2234	\N	\N	2	7	2023-11-27 16:51:51	2023-11-27 16:51:58	1701075120KhOq.mp3	\N		1	2023-11-27 17:00:02	2023-11-27 17:00:02	35
2235	\N	\N	2	1	2023-11-27 16:52:05	2023-11-27 16:52:06	1701075127ZZzr.mp3	\N		1	2023-11-27 17:00:02	2023-11-27 17:00:02	35
2236	\N	\N	2	1	2023-11-27 16:52:12	2023-11-27 16:52:13	17010751349ndK.mp3	\N		1	2023-11-27 17:00:02	2023-11-27 17:00:02	35
2237	\N	\N	2	1	2023-11-27 16:52:17	2023-11-27 16:52:18	17010751397t5n.mp3	\N		1	2023-11-27 17:00:02	2023-11-27 17:00:02	35
2238	\N	\N	2	\N	2023-11-27 16:52:20	2023-11-27 16:52:20	1701075141rPFj.mp3	\N		1	2023-11-27 17:00:02	2023-11-27 17:00:02	35
2239	\N	\N	2	1	2023-11-27 16:52:29	2023-11-27 16:52:30	1701075151x0an.mp3	\N		1	2023-11-27 17:00:02	2023-11-27 17:00:02	35
2240	\N	\N	2	1	2023-11-27 16:52:33	2023-11-27 16:52:34	1701075154OGIw.mp3	\N		1	2023-11-27 17:00:02	2023-11-27 17:00:02	35
2241	\N	\N	2	2	2023-11-27 16:52:35	2023-11-27 16:52:37	1701075158NCKZ.mp3	\N		1	2023-11-27 17:00:02	2023-11-27 17:00:02	35
2242	\N	\N	2	1	2023-11-27 16:52:56	2023-11-27 16:52:57	1701075178M61o.mp3	\N		1	2023-11-27 17:00:02	2023-11-27 17:00:02	35
2243	\N	\N	2	16	2023-11-27 16:52:59	2023-11-27 16:53:15	1701075196nq4S.mp3	\N		1	2023-11-27 17:00:02	2023-11-27 17:00:02	35
2244	\N	\N	2	8	2023-11-27 16:53:17	2023-11-27 16:53:25	17010752064uux.mp3	\N		1	2023-11-27 17:00:02	2023-11-27 17:00:02	35
2245	\N	\N	2	4	2023-11-27 16:53:26	2023-11-27 16:53:30	17010752113S6d.mp3	\N		1	2023-11-27 17:00:02	2023-11-27 17:00:02	35
2246	\N	\N	2	2	2023-11-27 16:53:31	2023-11-27 16:53:33	1701075213ngsW.mp3	\N		1	2023-11-27 17:00:02	2023-11-27 17:00:02	35
2247	\N	\N	2	1	2023-11-27 16:53:34	2023-11-27 16:53:35	1701075215SZsY.mp3	\N		1	2023-11-27 17:00:02	2023-11-27 17:00:02	35
2248	\N	\N	2	\N	2023-11-27 16:53:45	2023-11-27 16:53:45	17010752272ZqL.mp3	\N		1	2023-11-27 17:00:02	2023-11-27 17:00:02	35
2249	\N	\N	2	1	2023-11-27 16:53:46	2023-11-27 16:53:47	1701075228luS4.mp3	\N		1	2023-11-27 17:00:02	2023-11-27 17:00:02	35
2250	\N	\N	2	4	2023-11-27 17:03:18	2023-11-27 17:03:22	1701075803DPnI.mp3	\N		1	2023-11-27 17:10:02	2023-11-27 17:10:02	35
2251	\N	\N	2	4	2023-11-27 17:03:27	2023-11-27 17:03:31	1701075812RsEk.mp3	\N		1	2023-11-27 17:10:02	2023-11-27 17:10:02	35
2252	\N	\N	2	2	2023-11-27 17:03:35	2023-11-27 17:03:37	1701075818J1QM.mp3	\N		1	2023-11-27 17:10:02	2023-11-27 17:10:02	35
2253	\N	\N	2	2	2023-11-27 17:03:39	2023-11-27 17:03:41	1701075822Idnw.mp3	\N		1	2023-11-27 17:10:02	2023-11-27 17:10:02	35
2254	\N	\N	2	3	2023-11-27 17:03:44	2023-11-27 17:03:47	1701075827OISJ.mp3	\N		1	2023-11-27 17:10:02	2023-11-27 17:10:02	35
2255	\N	\N	2	10	2023-11-27 17:04:01	2023-11-27 17:04:11	170107585272w9.mp3	\N		1	2023-11-27 17:10:02	2023-11-27 17:10:02	35
2256	\N	\N	2	\N	2023-11-27 17:04:54	2023-11-27 17:04:54	1701075895LnaX.mp3	\N		1	2023-11-27 17:10:02	2023-11-27 17:10:02	35
2257	\N	\N	2	5	2023-11-27 17:04:59	2023-11-27 17:05:04	1701075905PyKT.mp3	\N		1	2023-11-27 17:10:02	2023-11-27 17:10:02	35
2258	\N	\N	2	14	2023-11-27 17:05:25	2023-11-27 17:05:39	1701075940zHmL.mp3	\N		1	2023-11-27 17:10:02	2023-11-27 17:10:02	35
2259	\N	\N	2	\N	2023-11-27 17:06:07	2023-11-27 17:06:07	17010759683mum.mp3	\N		1	2023-11-27 17:10:02	2023-11-27 17:10:02	35
2260	\N	\N	2	\N	2023-11-27 17:06:07	2023-11-27 17:06:07	1701075968odl2.mp3	\N		1	2023-11-27 17:10:02	2023-11-27 17:10:02	35
2261	\N	\N	2	7	2023-11-27 17:06:08	2023-11-27 17:06:15	1701075976d39L.mp3	\N		1	2023-11-27 17:10:02	2023-11-27 17:10:02	35
2262	\N	\N	2	1	2023-11-27 17:06:17	2023-11-27 17:06:18	17010759784dfE.mp3	\N		1	2023-11-27 17:10:02	2023-11-27 17:10:02	35
2263	\N	\N	2	9	2023-11-27 17:06:25	2023-11-27 17:06:34	1701075995U6T5.mp3	\N		1	2023-11-27 17:10:02	2023-11-27 17:10:02	35
2264	\N	\N	2	\N	2023-11-27 17:07:08	2023-11-27 17:07:08	1701076029yi46.mp3	\N		1	2023-11-27 17:10:02	2023-11-27 17:10:02	35
2265	\N	\N	2	8	2023-11-27 17:07:12	2023-11-27 17:07:20	1701076041ArIA.mp3	\N		1	2023-11-27 17:10:02	2023-11-27 17:10:02	35
2266	\N	\N	2	9	2023-11-27 17:07:29	2023-11-27 17:07:38	1701076059PNKa.mp3	\N		1	2023-11-27 17:10:02	2023-11-27 17:10:02	35
2267	\N	\N	2	5	2023-11-27 17:07:52	2023-11-27 17:07:57	1701076078t3SH.mp3	\N		1	2023-11-27 17:10:02	2023-11-27 17:10:02	35
2268	\N	\N	2	155177	2023-11-27 16:53:45	2023-11-29 12:00:02	17012304030A4V.mp3	\N		1	2023-11-29 12:10:02	2023-11-29 12:10:02	35
2269	\N	\N	2	155870	2023-11-27 17:06:05	2023-11-29 12:23:55	1701231840LAfE.mp3	\N		1	2023-11-29 12:30:02	2023-11-29 12:30:02	35
2270	\N	\N	2	\N	2023-11-29 13:08:16	2023-11-29 13:08:16	1701234497Jxjl.mp3	\N		1	2023-11-29 13:10:02	2023-11-29 13:10:02	35
2271	\N	\N	2	2	2023-11-29 13:10:07	2023-11-29 13:10:09	1701234610Z8v6.mp3	\N		1	2023-11-29 13:20:02	2023-11-29 13:20:02	35
2272	\N	\N	2	1	2023-11-29 13:10:16	2023-11-29 13:10:17	1701234617YM4f.mp3	\N		1	2023-11-29 13:20:02	2023-11-29 13:20:02	35
2273	\N	\N	2	1	2023-11-29 13:10:59	2023-11-29 13:11:00	1701234661Kq4n.mp3	\N		1	2023-11-29 13:20:02	2023-11-29 13:20:02	35
2274	\N	\N	2	3	2023-11-29 13:11:19	2023-11-29 13:11:22	1701234683tjQn.mp3	\N		1	2023-11-29 13:20:02	2023-11-29 13:20:02	35
2275	\N	\N	2	7	2023-11-29 13:12:21	2023-11-29 13:12:28	170123474847zd.mp3	\N		1	2023-11-29 13:20:02	2023-11-29 13:20:02	35
2276	\N	\N	2	4	2023-11-29 13:12:35	2023-11-29 13:12:39	1701234760dkuf.mp3	\N		1	2023-11-29 13:20:02	2023-11-29 13:20:02	35
2277	\N	\N	2	3	2023-11-29 13:13:03	2023-11-29 13:13:06	1701234787DZpq.mp3	\N		1	2023-11-29 13:20:02	2023-11-29 13:20:02	35
2278	\N	\N	2	3	2023-11-29 13:15:34	2023-11-29 13:15:37	1701234938Wxid.mp3	\N		1	2023-11-29 13:20:02	2023-11-29 13:20:02	35
2279	\N	\N	2	1	2023-11-29 13:15:59	2023-11-29 13:16:00	170123496086WP.mp3	\N		1	2023-11-29 13:20:02	2023-11-29 13:20:02	35
2280	\N	\N	2	3	2023-11-29 13:15:59	2023-11-29 13:16:02	1701234962B1LH.mp3	\N		1	2023-11-29 13:20:02	2023-11-29 13:20:02	35
2281	\N	\N	2	7	2023-11-29 13:16:02	2023-11-29 13:16:09	1701234971mSvR.mp3	\N		1	2023-11-29 13:20:02	2023-11-29 13:20:02	35
2282	\N	\N	2	\N	2023-11-29 13:16:11	2023-11-29 13:16:11	1701234972wIPD.mp3	\N		1	2023-11-29 13:20:02	2023-11-29 13:20:02	35
2283	\N	\N	2	2	2023-11-29 13:16:55	2023-11-29 13:16:57	1701235017KVLf.mp3	\N		1	2023-11-29 13:20:02	2023-11-29 13:20:02	35
2284	\N	\N	2	5	2023-11-29 13:17:14	2023-11-29 13:17:19	1701235039Pcrl.mp3	\N		1	2023-11-29 13:20:02	2023-11-29 13:20:02	35
2285	\N	\N	2	2	2023-11-29 13:17:20	2023-11-29 13:17:22	1701235043yjKC.mp3	\N		1	2023-11-29 13:20:02	2023-11-29 13:20:02	35
2286	\N	\N	2	1	2023-11-29 13:17:47	2023-11-29 13:17:48	1701235069gKls.mp3	\N		1	2023-11-29 13:20:02	2023-11-29 13:20:02	35
2287	\N	\N	2	6	2023-11-29 13:17:45	2023-11-29 13:17:51	1701235072HHsu.mp3	\N		1	2023-11-29 13:20:02	2023-11-29 13:20:02	35
2288	\N	\N	2	1	2023-11-29 13:17:53	2023-11-29 13:17:54	17012350751rXP.mp3	\N		1	2023-11-29 13:20:02	2023-11-29 13:20:02	35
2289	\N	\N	2	1	2023-11-29 13:18:00	2023-11-29 13:18:01	1701235081rX6u.mp3	\N		1	2023-11-29 13:20:02	2023-11-29 13:20:02	35
2290	\N	\N	2	\N	2023-11-29 13:24:25	2023-11-29 13:24:25	1701235466JxOM.mp3	\N		1	2023-11-29 13:30:02	2023-11-29 13:30:02	35
2291	\N	\N	2	2	2023-11-29 16:12:34	2023-11-29 16:12:36	1701245558DmDZ.mp3	\N		1	2023-11-29 16:20:02	2023-11-29 16:20:02	35
2292	\N	\N	2	3	2023-11-30 09:56:30	2023-11-30 09:56:33	1701309394dPxs.mp3	\N		1	2023-11-30 10:00:02	2023-11-30 10:00:02	35
2293	\N	\N	2	2	2023-11-30 09:58:58	2023-11-30 09:59:00	1701309540oTGG.mp3	\N		1	2023-11-30 10:00:02	2023-11-30 10:00:02	35
2294	\N	\N	2	2	2023-11-30 09:59:07	2023-11-30 09:59:09	1701309550AAjn.mp3	\N		1	2023-11-30 10:00:02	2023-11-30 10:00:02	35
2295	\N	\N	2	1	2023-11-30 10:02:42	2023-11-30 10:02:43	1701309764hZxp.mp3	\N		1	2023-11-30 10:10:03	2023-11-30 10:10:03	35
2296	\N	\N	2	2	2023-11-30 10:03:06	2023-11-30 10:03:08	1701309788JvsJ.mp3	\N		1	2023-11-30 10:10:03	2023-11-30 10:10:03	35
2297	\N	\N	2	\N	2023-11-30 10:03:08	2023-11-30 10:03:08	1701309789DeCJ.mp3	\N		1	2023-11-30 10:10:03	2023-11-30 10:10:03	35
2298	\N	\N	2	3	2023-11-30 10:03:09	2023-11-30 10:03:12	1701309794xLaQ.mp3	\N		1	2023-11-30 10:10:03	2023-11-30 10:10:03	35
2299	\N	\N	2	7	2023-11-30 10:03:16	2023-11-30 10:03:23	1701309804tQyg.mp3	\N		1	2023-11-30 10:10:03	2023-11-30 10:10:03	35
2300	\N	\N	2	4	2023-11-30 10:03:32	2023-11-30 10:03:36	1701309817IpfR.mp3	\N		1	2023-11-30 10:10:03	2023-11-30 10:10:03	35
2301	\N	\N	2	4	2023-11-30 10:03:38	2023-11-30 10:03:42	1701309822UlWG.mp3	\N		1	2023-11-30 10:10:03	2023-11-30 10:10:03	35
2302	\N	\N	2	4	2023-11-30 10:03:53	2023-11-30 10:03:57	1701309838t9fw.mp3	\N		1	2023-11-30 10:10:03	2023-11-30 10:10:03	35
2303	\N	\N	2	\N	2023-11-30 10:07:06	2023-11-30 10:07:06	1701310027VRfL.mp3	\N		1	2023-11-30 10:10:03	2023-11-30 10:10:03	35
2304	\N	\N	2	4	2023-11-30 10:07:20	2023-11-30 10:07:24	1701310044JECc.mp3	\N		1	2023-11-30 10:10:03	2023-11-30 10:10:03	35
2305	\N	\N	2	2	2023-11-30 10:09:35	2023-11-30 10:09:37	1701310178zd3c.mp3	\N		1	2023-11-30 10:10:03	2023-11-30 10:10:03	35
2306	\N	\N	2	2	2023-11-30 10:10:30	2023-11-30 10:10:32	1701310233fRnS.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2307	\N	\N	2	\N	2023-11-30 10:10:56	2023-11-30 10:10:56	1701310257blmS.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2308	\N	\N	2	4	2023-11-30 10:11:21	2023-11-30 10:11:25	1701310285FSZp.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2309	\N	\N	2	1	2023-11-30 10:11:38	2023-11-30 10:11:39	1701310300jtVX.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2310	\N	\N	2	5	2023-11-30 10:11:45	2023-11-30 10:11:50	1701310311SF1y.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2311	\N	\N	2	5	2023-11-30 10:12:06	2023-11-30 10:12:11	1701310331qSTm.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2312	\N	\N	2	2	2023-11-30 10:12:26	2023-11-30 10:12:28	1701310349fkXk.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2313	\N	\N	2	3	2023-11-30 10:12:31	2023-11-30 10:12:34	1701310355PaRd.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2314	\N	\N	2	2	2023-11-30 10:12:36	2023-11-30 10:12:38	1701310359I7Ec.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2315	\N	\N	2	4	2023-11-30 10:12:50	2023-11-30 10:12:54	17013103759TgP.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2316	\N	\N	2	5	2023-11-30 10:13:03	2023-11-30 10:13:08	1701310390N615.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2317	\N	\N	2	3	2023-11-30 10:13:13	2023-11-30 10:13:16	1701310396FASq.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2318	\N	\N	2	3	2023-11-30 10:13:19	2023-11-30 10:13:22	1701310404Dfbd.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2319	\N	\N	2	1	2023-11-30 10:13:23	2023-11-30 10:13:24	1701310406hR8L.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2320	\N	\N	2	\N	2023-11-30 10:13:35	2023-11-30 10:13:35	1701310416PLpQ.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2321	\N	\N	2	2	2023-11-30 10:13:37	2023-11-30 10:13:39	17013104208nPm.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2322	\N	\N	2	2	2023-11-30 10:13:43	2023-11-30 10:13:45	17013104268cBu.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2323	\N	\N	2	2	2023-11-30 10:13:47	2023-11-30 10:13:49	17013104305p9z.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2324	\N	\N	2	2	2023-11-30 10:13:58	2023-11-30 10:14:00	17013104418nbF.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2325	\N	\N	2	4	2023-11-30 10:14:01	2023-11-30 10:14:05	17013104460FST.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2326	\N	\N	2	\N	2023-11-30 10:14:10	2023-11-30 10:14:10	1701310451Itkt.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2327	\N	\N	2	1	2023-11-30 10:14:13	2023-11-30 10:14:14	1701310455mcM1.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2328	\N	\N	2	\N	2023-11-30 10:14:17	2023-11-30 10:14:17	1701310460mfaN.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2329	\N	\N	2	2	2023-11-30 10:14:17	2023-11-30 10:14:19	1701310461sz8h.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2330	\N	\N	2	1	2023-11-30 10:14:34	2023-11-30 10:14:35	1701310475nuyB.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2331	\N	\N	2	2	2023-11-30 10:14:37	2023-11-30 10:14:39	1701310480Zjur.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2332	\N	\N	2	\N	2023-11-30 10:14:43	2023-11-30 10:14:43	17013104844Og7.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2333	\N	\N	2	5	2023-11-30 10:14:47	2023-11-30 10:14:52	17013104937bb0.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2334	\N	\N	2	2	2023-11-30 10:15:22	2023-11-30 10:15:24	1701310525Eb9N.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2335	\N	\N	2	4	2023-11-30 10:15:26	2023-11-30 10:15:30	1701310530zFBO.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2336	\N	\N	2	4	2023-11-30 10:15:43	2023-11-30 10:15:47	1701310547F58q.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2337	\N	\N	2	6	2023-11-30 10:15:57	2023-11-30 10:16:03	1701310563ERY3.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2338	\N	\N	2	2	2023-11-30 10:16:06	2023-11-30 10:16:08	1701310569KrOQ.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2339	\N	\N	2	2	2023-11-30 10:16:11	2023-11-30 10:16:13	1701310576vvmP.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2340	\N	\N	2	2	2023-11-30 10:16:16	2023-11-30 10:16:18	1701310582rXc3.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2341	\N	\N	2	\N	2023-11-30 10:16:29	2023-11-30 10:16:29	17013105907RAe.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2342	\N	\N	2	5	2023-11-30 10:16:30	2023-11-30 10:16:35	1701310596ZhZO.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2343	\N	\N	2	4	2023-11-30 10:16:40	2023-11-30 10:16:44	1701310605JZRh.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2344	\N	\N	2	2	2023-11-30 10:16:51	2023-11-30 10:16:53	1701310614MWBV.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2345	\N	\N	2	1	2023-11-30 10:16:54	2023-11-30 10:16:55	17013106165UU5.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2346	\N	\N	2	1	2023-11-30 10:17:17	2023-11-30 10:17:18	1701310639i559.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2347	\N	\N	2	2	2023-11-30 10:17:20	2023-11-30 10:17:22	1701310643BpH8.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2348	\N	\N	2	3	2023-11-30 10:17:31	2023-11-30 10:17:34	1701310655U9PM.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2349	\N	\N	2	\N	2023-11-30 10:17:37	2023-11-30 10:17:37	1701310658cfhc.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2350	\N	\N	2	\N	2023-11-30 10:17:46	2023-11-30 10:17:46	1701310670lPkm.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2351	\N	\N	2	2	2023-11-30 10:17:46	2023-11-30 10:17:48	170131067068Q0.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2352	\N	\N	2	4	2023-11-30 10:17:55	2023-11-30 10:17:59	1701310679lS0Q.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2353	\N	\N	2	\N	2023-11-30 10:18:00	2023-11-30 10:18:00	1701310681YMhz.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2354	\N	\N	2	2	2023-11-30 10:18:07	2023-11-30 10:18:09	1701310690Hamy.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2355	\N	\N	2	\N	2023-11-30 10:18:18	2023-11-30 10:18:18	1701310698dt4t.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2356	\N	\N	2	4	2023-11-30 10:18:18	2023-11-30 10:18:22	1701310702cdB0.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2357	\N	\N	2	4	2023-11-30 10:18:41	2023-11-30 10:18:45	1701310727H1x4.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2358	\N	\N	2	4	2023-11-30 10:19:50	2023-11-30 10:19:54	1701310795HO41.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2359	\N	\N	2	1	2023-11-30 10:19:57	2023-11-30 10:19:58	17013107986RTo.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2360	\N	\N	2	1	2023-11-30 10:19:58	2023-11-30 10:19:59	1701310800yQeX.mp3	\N		1	2023-11-30 10:20:02	2023-11-30 10:20:02	35
2361	\N	\N	2	4	2023-11-30 10:20:00	2023-11-30 10:20:04	1701310805rhQG.mp3	\N		1	2023-11-30 10:30:03	2023-11-30 10:30:03	35
2362	\N	\N	2	\N	2023-11-30 10:20:11	2023-11-30 10:20:11	1701310811ByGJ.mp3	\N		1	2023-11-30 10:30:03	2023-11-30 10:30:03	35
2363	\N	\N	2	1	2023-11-30 10:20:15	2023-11-30 10:20:16	1701310816A9V5.mp3	\N		1	2023-11-30 10:30:03	2023-11-30 10:30:03	35
2364	\N	\N	2	1	2023-11-30 10:20:23	2023-11-30 10:20:24	1701310825lq1Q.mp3	\N		1	2023-11-30 10:30:03	2023-11-30 10:30:03	35
2365	\N	\N	2	3	2023-11-30 10:20:27	2023-11-30 10:20:30	1701310830jF1V.mp3	\N		1	2023-11-30 10:30:03	2023-11-30 10:30:03	35
2366	\N	\N	2	\N	2023-11-30 10:21:28	2023-11-30 10:21:28	1701310889AsXx.mp3	\N		1	2023-11-30 10:30:03	2023-11-30 10:30:03	35
2367	\N	\N	2	1	2023-11-30 10:21:38	2023-11-30 10:21:39	1701310900C0fp.mp3	\N		1	2023-11-30 10:30:03	2023-11-30 10:30:03	35
2368	\N	\N	2	1372	2023-11-30 10:02:44	2023-11-30 10:25:36	1701311140bLUU.mp3	\N		1	2023-11-30 10:30:03	2023-11-30 10:30:03	35
2369	\N	\N	2	\N	2023-11-30 10:26:14	2023-11-30 10:26:14	17013111758F7N.mp3	\N		1	2023-11-30 10:30:03	2023-11-30 10:30:03	35
2370	\N	\N	2	\N	2023-11-30 10:26:21	2023-11-30 10:26:21	1701311181O9fz.mp3	\N		1	2023-11-30 10:30:03	2023-11-30 10:30:03	35
2371	\N	\N	2	\N	2023-11-30 10:26:37	2023-11-30 10:26:37	17013111982Fsi.mp3	\N		1	2023-11-30 10:30:03	2023-11-30 10:30:03	35
2372	\N	\N	2	9	2023-11-30 10:26:55	2023-11-30 10:27:04	1701311224oC3G.mp3	\N		1	2023-11-30 10:30:03	2023-11-30 10:30:03	35
2373	\N	\N	2	10	2023-11-30 10:27:08	2023-11-30 10:27:18	1701311239LCwI.mp3	\N		1	2023-11-30 10:30:03	2023-11-30 10:30:03	35
2374	\N	\N	2	5	2023-11-30 10:27:26	2023-11-30 10:27:31	1701311252HOt5.mp3	\N		1	2023-11-30 10:30:03	2023-11-30 10:30:03	35
2375	\N	\N	2	9	2023-11-30 10:27:47	2023-11-30 10:27:56	17013112760d33.mp3	\N		1	2023-11-30 10:30:03	2023-11-30 10:30:03	35
2376	\N	\N	2	2	2023-11-30 10:28:44	2023-11-30 10:28:46	1701311328YWZr.mp3	\N		1	2023-11-30 10:30:03	2023-11-30 10:30:03	35
2377	\N	\N	2	2	2023-11-30 10:28:49	2023-11-30 10:28:51	17013113329L4S.mp3	\N		1	2023-11-30 10:30:03	2023-11-30 10:30:03	35
2378	\N	\N	2	2	2023-11-30 10:28:55	2023-11-30 10:28:57	17013113380D2m.mp3	\N		1	2023-11-30 10:30:03	2023-11-30 10:30:03	35
2379	\N	\N	2	3	2023-11-30 10:29:17	2023-11-30 10:29:20	1701311361QT0p.mp3	\N		1	2023-11-30 10:30:03	2023-11-30 10:30:03	35
2380	\N	\N	2	2	2023-11-30 10:29:21	2023-11-30 10:29:23	17013113647Hpv.mp3	\N		1	2023-11-30 10:30:03	2023-11-30 10:30:03	35
2381	\N	\N	2	4	2023-11-30 10:29:28	2023-11-30 10:29:32	1701311373mn1t.mp3	\N		1	2023-11-30 10:30:03	2023-11-30 10:30:03	35
2382	\N	\N	2	3	2023-11-30 10:29:34	2023-11-30 10:29:37	1701311378ZVeF.mp3	\N		1	2023-11-30 10:30:03	2023-11-30 10:30:03	35
2383	\N	\N	2	4	2023-11-30 10:29:41	2023-11-30 10:29:45	1701311385FEaB.mp3	\N		1	2023-11-30 10:30:03	2023-11-30 10:30:03	35
2384	\N	\N	2	2	2023-11-30 10:29:48	2023-11-30 10:29:50	1701311391YRmM.mp3	\N		1	2023-11-30 10:30:03	2023-11-30 10:30:03	35
2385	\N	\N	2	3	2023-11-30 10:29:54	2023-11-30 10:29:57	1701311398zMh1.mp3	\N		1	2023-11-30 10:30:03	2023-11-30 10:30:03	35
2386	\N	\N	2	3	2023-11-30 10:29:58	2023-11-30 10:30:01	1701311402QvhA.mp3	\N		1	2023-11-30 10:30:03	2023-11-30 10:30:03	35
2387	\N	\N	2	2	2023-11-30 10:30:05	2023-11-30 10:30:07	1701311408oqGa.mp3	\N		1	2023-11-30 10:40:02	2023-11-30 10:40:02	35
2388	\N	\N	2	3	2023-11-30 10:30:12	2023-11-30 10:30:15	17013114163rsc.mp3	\N		1	2023-11-30 10:40:02	2023-11-30 10:40:02	35
2389	\N	\N	2	1	2023-11-30 10:30:34	2023-11-30 10:30:35	1701311435jlvg.mp3	\N		1	2023-11-30 10:40:02	2023-11-30 10:40:02	35
2390	\N	\N	2	\N	2023-11-30 10:30:39	2023-11-30 10:30:39	1701311440AqoR.mp3	\N		1	2023-11-30 10:40:02	2023-11-30 10:40:02	35
2391	\N	\N	2	\N	2023-11-30 10:55:24	2023-11-30 10:55:24	1701312925Ep22.mp3	\N		1	2023-11-30 11:00:02	2023-11-30 11:00:02	35
2392	\N	\N	2	\N	2023-11-30 10:55:25	2023-11-30 10:55:25	1701312925blHq.mp3	\N		1	2023-11-30 11:00:02	2023-11-30 11:00:02	35
2393	\N	\N	2	\N	2023-11-30 10:55:25	2023-11-30 10:55:25	1701312926aSxW.mp3	\N		1	2023-11-30 11:00:02	2023-11-30 11:00:02	35
2394	\N	\N	2	1	2023-11-30 10:55:28	2023-11-30 10:55:29	17013129302Lv9.mp3	\N		1	2023-11-30 11:00:02	2023-11-30 11:00:02	35
2395	\N	\N	2	2	2023-11-30 11:12:02	2023-11-30 11:12:04	1701313924Jus9.mp3	\N		1	2023-11-30 11:20:02	2023-11-30 11:20:02	35
2396	\N	\N	2	\N	2023-11-30 11:12:09	2023-11-30 11:12:09	1701313930dYte.mp3	\N		1	2023-11-30 11:20:02	2023-11-30 11:20:02	35
2397	\N	\N	2	\N	2023-11-30 11:12:11	2023-11-30 11:12:11	1701313932X7E9.mp3	\N		1	2023-11-30 11:20:02	2023-11-30 11:20:02	35
2398	\N	\N	2	\N	2023-11-30 11:12:18	2023-11-30 11:12:18	1701313939qP93.mp3	\N		1	2023-11-30 11:20:02	2023-11-30 11:20:02	35
2399	\N	\N	2	2	2023-11-30 11:12:26	2023-11-30 11:12:28	1701313949Lupk.mp3	\N		1	2023-11-30 11:20:02	2023-11-30 11:20:02	35
2400	\N	\N	2	1	2023-11-30 11:12:28	2023-11-30 11:12:29	17013139508rRD.mp3	\N		1	2023-11-30 11:20:02	2023-11-30 11:20:02	35
2401	\N	\N	2	2	2023-11-30 11:12:38	2023-11-30 11:12:40	1701313961o2zi.mp3	\N		1	2023-11-30 11:20:02	2023-11-30 11:20:02	35
2402	\N	\N	2	1	2023-11-30 11:12:56	2023-11-30 11:12:57	1701313978LpbN.mp3	\N		1	2023-11-30 11:20:02	2023-11-30 11:20:02	35
2403	\N	\N	2	1	2023-11-30 11:12:59	2023-11-30 11:13:00	1701313981mLIY.mp3	\N		1	2023-11-30 11:20:02	2023-11-30 11:20:02	35
2404	\N	\N	2	1	2023-11-30 11:13:01	2023-11-30 11:13:02	1701313984ZYRz.mp3	\N		1	2023-11-30 11:20:02	2023-11-30 11:20:02	35
2405	\N	\N	2	\N	2023-11-30 11:13:50	2023-11-30 11:13:50	17013140304dGa.mp3	\N		1	2023-11-30 11:20:02	2023-11-30 11:20:02	35
2406	\N	\N	2	1	2023-11-30 11:13:51	2023-11-30 11:13:52	1701314033lcpS.mp3	\N		1	2023-11-30 11:20:02	2023-11-30 11:20:02	35
2407	\N	\N	2	1	2023-11-30 11:13:54	2023-11-30 11:13:55	1701314036pcny.mp3	\N		1	2023-11-30 11:20:02	2023-11-30 11:20:02	35
2408	\N	\N	2	\N	2023-11-30 11:13:56	2023-11-30 11:13:56	1701314037VHJ2.mp3	\N		1	2023-11-30 11:20:02	2023-11-30 11:20:02	35
2409	\N	\N	2	2	2023-11-30 11:15:11	2023-11-30 11:15:13	1701314114YxsW.mp3	\N		1	2023-11-30 11:20:02	2023-11-30 11:20:02	35
2410	\N	\N	2	1	2023-11-30 11:15:14	2023-11-30 11:15:15	1701314116IU8h.mp3	\N		1	2023-11-30 11:20:02	2023-11-30 11:20:02	35
2411	\N	\N	2	2	2023-11-30 11:18:50	2023-11-30 11:18:52	1701314333cBSa.mp3	\N		1	2023-11-30 11:20:02	2023-11-30 11:20:02	35
2412	\N	\N	2	1	2023-11-30 11:18:54	2023-11-30 11:18:55	17013143354g2m.mp3	\N		1	2023-11-30 11:20:02	2023-11-30 11:20:02	35
2413	\N	\N	2	1	2023-11-30 11:18:58	2023-11-30 11:18:59	1701314340GrEa.mp3	\N		1	2023-11-30 11:20:02	2023-11-30 11:20:02	35
2414	\N	\N	2	1	2023-11-30 11:18:58	2023-11-30 11:18:59	1701314340fOKP.mp3	\N		1	2023-11-30 11:20:02	2023-11-30 11:20:02	35
2415	\N	\N	2	\N	2023-11-30 11:19:00	2023-11-30 11:19:00	1701314341u3FT.mp3	\N		1	2023-11-30 11:20:02	2023-11-30 11:20:02	35
2416	\N	\N	2	\N	2023-11-30 11:19:43	2023-11-30 11:19:43	17013143840p2M.mp3	\N		1	2023-11-30 11:20:02	2023-11-30 11:20:02	35
2417	\N	\N	2	1	2023-11-30 11:20:18	2023-11-30 11:20:19	1701314419HRpZ.mp3	\N		1	2023-11-30 11:30:02	2023-11-30 11:30:02	35
2418	\N	\N	2	1	2023-11-30 11:20:21	2023-11-30 11:20:22	1701314423WpSr.mp3	\N		1	2023-11-30 11:30:02	2023-11-30 11:30:02	35
2419	\N	\N	2	1	2023-11-30 11:20:23	2023-11-30 11:20:24	17013144243m9y.mp3	\N		1	2023-11-30 11:30:02	2023-11-30 11:30:02	35
2420	\N	\N	2	1	2023-11-30 11:21:27	2023-11-30 11:21:28	1701314489q2tc.mp3	\N		1	2023-11-30 11:30:02	2023-11-30 11:30:02	35
2421	\N	\N	2	\N	2023-11-30 11:21:31	2023-11-30 11:21:31	170131449255uE.mp3	\N		1	2023-11-30 11:30:02	2023-11-30 11:30:02	35
2422	\N	\N	2	1	2023-11-30 11:21:37	2023-11-30 11:21:38	1701314498QP2M.mp3	\N		1	2023-11-30 11:30:02	2023-11-30 11:30:02	35
2423	\N	\N	2	\N	2023-11-30 11:22:05	2023-11-30 11:22:05	1701314526Wt5r.mp3	\N		1	2023-11-30 11:30:02	2023-11-30 11:30:02	35
2424	\N	\N	2	4295	2023-11-30 10:17:45	2023-11-30 11:29:20	1701314963DSs7.mp3	\N		1	2023-11-30 11:30:02	2023-11-30 11:30:02	35
2425	\N	\N	2	4527	2023-11-30 10:18:17	2023-11-30 11:33:44	1701315226HQhJ.mp3	\N		1	2023-11-30 11:40:03	2023-11-30 11:40:03	35
2426	\N	\N	2	5	2023-11-30 11:47:42	2023-11-30 11:47:47	1701316067gjmd.mp3	\N		1	2023-11-30 11:50:02	2023-11-30 11:50:02	35
2427	\N	\N	2	1	2023-11-30 11:47:46	2023-11-30 11:47:47	1701316068tXhV.mp3	\N		1	2023-11-30 11:50:02	2023-11-30 11:50:02	35
2428	\N	\N	2	1	2023-11-30 11:47:58	2023-11-30 11:47:59	1701316080Q5GK.mp3	\N		1	2023-11-30 11:50:02	2023-11-30 11:50:02	35
2429	\N	\N	2	4	2023-11-30 11:47:56	2023-11-30 11:48:00	17013160806V2L.mp3	\N		1	2023-11-30 11:50:02	2023-11-30 11:50:02	35
2430	\N	\N	2	2	2023-11-30 11:48:07	2023-11-30 11:48:09	1701316090n5sZ.mp3	\N		1	2023-11-30 11:50:02	2023-11-30 11:50:02	35
2431	\N	\N	2	3	2023-11-30 11:48:12	2023-11-30 11:48:15	1701316096pFVM.mp3	\N		1	2023-11-30 11:50:02	2023-11-30 11:50:02	35
2432	\N	\N	2	5	2023-11-30 11:48:18	2023-11-30 11:48:23	1701316103WsLu.mp3	\N		1	2023-11-30 11:50:02	2023-11-30 11:50:02	35
2892	\N	\N	2	\N	2023-12-16 19:31:12	2023-12-16 19:31:12	1702726273AKYX.mp3	\N		1	2023-12-16 19:40:03	2023-12-16 19:40:03	35
2433	\N	\N	2	5	2023-11-30 11:48:26	2023-11-30 11:48:31	1701316112fOjF.mp3	\N		1	2023-11-30 11:50:02	2023-11-30 11:50:02	35
2434	\N	\N	2	5023	2023-11-30 10:26:33	2023-11-30 11:50:16	17013162195XDS.mp3	\N		1	2023-11-30 12:00:03	2023-11-30 12:00:03	35
2435	\N	\N	2	3	2023-11-30 11:50:23	2023-11-30 11:50:26	1701316227wdKA.mp3	\N		1	2023-11-30 12:00:03	2023-11-30 12:00:03	35
2436	\N	\N	2	2	2023-11-30 11:50:28	2023-11-30 11:50:30	1701316231zSL0.mp3	\N		1	2023-11-30 12:00:03	2023-11-30 12:00:03	35
2437	\N	\N	2	3	2023-11-30 11:50:34	2023-11-30 11:50:37	1701316238EEoz.mp3	\N		1	2023-11-30 12:00:03	2023-11-30 12:00:03	35
2438	\N	\N	2	3	2023-11-30 11:50:47	2023-11-30 11:50:50	1701316251NhIb.mp3	\N		1	2023-11-30 12:00:03	2023-11-30 12:00:03	35
2439	\N	\N	2	2	2023-11-30 11:50:52	2023-11-30 11:50:54	1701316255XaYz.mp3	\N		1	2023-11-30 12:00:03	2023-11-30 12:00:03	35
2440	\N	\N	2	5007	2023-11-30 10:27:34	2023-11-30 11:51:01	1701316261XjCF.mp3	\N		1	2023-11-30 12:00:03	2023-11-30 12:00:03	35
2441	\N	\N	2	3	2023-11-30 15:37:41	2023-11-30 15:37:44	1701329865U6Gd.mp3	\N		1	2023-11-30 15:40:03	2023-11-30 15:40:03	35
2442	\N	\N	2	18605	2023-11-30 10:28:05	2023-11-30 15:38:10	1701329890Db7i.mp3	\N		1	2023-11-30 15:40:03	2023-11-30 15:40:03	35
2443	\N	\N	2	18968	2023-11-30 10:28:15	2023-11-30 15:44:23	1701330264q9F7.mp3	\N		1	2023-11-30 15:50:02	2023-11-30 15:50:02	35
2444	\N	\N	2	20493	2023-11-30 11:50:46	2023-11-30 17:32:19	17013367443TJ1.mp3	\N		1	2023-11-30 17:40:02	2023-11-30 17:40:02	35
2445	\N	\N	2	6991	2023-11-30 15:38:02	2023-11-30 17:34:33	1701336874wrz9.mp3	\N		1	2023-11-30 17:40:02	2023-11-30 17:40:02	35
2446	\N	\N	2	\N	2023-12-01 11:27:39	2023-12-01 11:27:39	1701401260RstT.mp3	\N		1	2023-12-01 11:30:03	2023-12-01 11:30:03	35
2447	\N	\N	2	1	2023-12-01 13:45:20	2023-12-01 13:45:21	1701409522OySt.mp3	\N		1	2023-12-01 13:50:02	2023-12-01 13:50:02	35
2448	\N	\N	2	1	2023-12-01 13:45:24	2023-12-01 13:45:25	170140952620gD.mp3	\N		1	2023-12-01 13:50:02	2023-12-01 13:50:02	35
2449	\N	\N	2	\N	2023-12-01 14:14:32	2023-12-01 14:14:32	17014112736mKV.mp3	\N		1	2023-12-01 14:20:02	2023-12-01 14:20:02	35
2450	\N	\N	2	1	2023-12-01 14:14:34	2023-12-01 14:14:35	1701411275sLgt.mp3	\N		1	2023-12-01 14:20:02	2023-12-01 14:20:02	35
2451	\N	\N	2	1	2023-12-01 14:14:43	2023-12-01 14:14:44	1701411285vPsq.mp3	\N		1	2023-12-01 14:20:02	2023-12-01 14:20:02	35
2452	\N	\N	2	1	2023-12-01 14:14:48	2023-12-01 14:14:49	1701411289MnCS.mp3	\N		1	2023-12-01 14:20:02	2023-12-01 14:20:02	35
2453	\N	\N	2	\N	2023-12-01 14:15:01	2023-12-01 14:15:01	1701411301Kqks.mp3	\N		1	2023-12-01 14:20:02	2023-12-01 14:20:02	35
2454	\N	\N	2	1	2023-12-01 14:15:03	2023-12-01 14:15:04	1701411306OnCb.mp3	\N		1	2023-12-01 14:20:02	2023-12-01 14:20:02	35
2455	\N	\N	2	1	2023-12-01 14:15:06	2023-12-01 14:15:07	1701411308Kihp.mp3	\N		1	2023-12-01 14:20:02	2023-12-01 14:20:02	35
2456	\N	\N	2	1	2023-12-01 14:15:13	2023-12-01 14:15:14	1701411315wsDn.mp3	\N		1	2023-12-01 14:20:02	2023-12-01 14:20:02	35
2457	\N	\N	2	2	2023-12-01 14:15:16	2023-12-01 14:15:18	1701411319euD9.mp3	\N		1	2023-12-01 14:20:02	2023-12-01 14:20:02	35
2458	\N	\N	2	2	2023-12-01 14:15:41	2023-12-01 14:15:43	1701411344YDVZ.mp3	\N		1	2023-12-01 14:20:02	2023-12-01 14:20:02	35
2459	\N	\N	2	\N	2023-12-01 16:57:46	2023-12-01 16:57:46	1701421067COvH.mp3	\N		1	2023-12-01 17:00:03	2023-12-01 17:00:03	35
2460	\N	\N	2	\N	2023-12-01 16:58:31	2023-12-01 16:58:31	1701421111uuoI.mp3	\N		1	2023-12-01 17:00:03	2023-12-01 17:00:03	35
2461	\N	\N	2	\N	2023-12-01 16:58:32	2023-12-01 16:58:32	1701421113B8W1.mp3	\N		1	2023-12-01 17:00:03	2023-12-01 17:00:03	35
2462	\N	\N	2	3	2023-12-04 09:31:41	2023-12-04 09:31:44	1701653509wxc7.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2463	\N	\N	2	2	2023-12-04 09:31:55	2023-12-04 09:31:57	1701653519Zvyw.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2464	\N	\N	2	1	2023-12-04 09:32:02	2023-12-04 09:32:03	1701653524f5i2.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2465	\N	\N	2	1	2023-12-04 09:32:06	2023-12-04 09:32:07	1701653528Pres.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2466	\N	\N	2	1	2023-12-04 09:32:19	2023-12-04 09:32:20	1701653541RkFT.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2467	\N	\N	2	1	2023-12-04 09:32:29	2023-12-04 09:32:30	17016535500iy5.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2468	\N	\N	2	4	2023-12-04 09:32:42	2023-12-04 09:32:46	1701653567nY4T.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2469	\N	\N	2	1	2023-12-04 09:32:59	2023-12-04 09:33:00	1701653580wyIw.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2470	\N	\N	2	4	2023-12-04 09:33:14	2023-12-04 09:33:18	1701653598xvMg.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2471	\N	\N	2	1	2023-12-04 09:33:20	2023-12-04 09:33:21	17016536020zEt.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2472	\N	\N	2	1	2023-12-04 09:33:33	2023-12-04 09:33:34	1701653615SYEo.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2473	\N	\N	2	2	2023-12-04 09:33:43	2023-12-04 09:33:45	1701653625ajbO.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2474	\N	\N	2	2	2023-12-04 09:33:48	2023-12-04 09:33:50	1701653631CFkw.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2475	\N	\N	2	3	2023-12-04 09:33:55	2023-12-04 09:33:58	1701653639nwg8.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2476	\N	\N	2	1	2023-12-04 09:34:03	2023-12-04 09:34:04	17016536452Hfy.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2477	\N	\N	2	2	2023-12-04 09:34:05	2023-12-04 09:34:07	1701653648S4iZ.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2478	\N	\N	2	2	2023-12-04 09:34:08	2023-12-04 09:34:10	17016536516dRJ.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2479	\N	\N	2	1	2023-12-04 09:34:15	2023-12-04 09:34:16	1701653657udoQ.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2480	\N	\N	2	2	2023-12-04 09:34:18	2023-12-04 09:34:20	1701653660Y5RT.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2481	\N	\N	2	1	2023-12-04 09:34:28	2023-12-04 09:34:29	17016536698h4d.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2482	\N	\N	2	\N	2023-12-04 09:34:30	2023-12-04 09:34:30	1701653671XmH3.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2483	\N	\N	2	\N	2023-12-04 09:34:31	2023-12-04 09:34:31	1701653672OjHI.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2484	\N	\N	2	1	2023-12-04 09:34:35	2023-12-04 09:34:36	17016536772S3C.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2485	\N	\N	2	\N	2023-12-04 09:34:38	2023-12-04 09:34:38	1701653679nZlU.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2486	\N	\N	2	2	2023-12-04 09:34:40	2023-12-04 09:34:42	1701653683VNGu.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2487	\N	\N	2	\N	2023-12-04 09:34:54	2023-12-04 09:34:54	17016536955BZw.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2488	\N	\N	2	1	2023-12-04 09:34:56	2023-12-04 09:34:57	1701653697Rm4B.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2489	\N	\N	2	2	2023-12-04 09:35:01	2023-12-04 09:35:03	1701653704iMVp.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2490	\N	\N	2	2	2023-12-04 09:35:04	2023-12-04 09:35:06	1701653708e8wu.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2491	\N	\N	2	\N	2023-12-04 09:35:19	2023-12-04 09:35:19	17016537205Y2g.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2492	\N	\N	2	2	2023-12-04 09:35:21	2023-12-04 09:35:23	17016537237wM7.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2493	\N	\N	2	1	2023-12-04 09:35:24	2023-12-04 09:35:25	1701653725WK67.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2494	\N	\N	2	1	2023-12-04 09:35:31	2023-12-04 09:35:32	1701653733u9rl.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2495	\N	\N	2	2	2023-12-04 09:35:36	2023-12-04 09:35:38	1701653739CG3Z.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2496	\N	\N	2	1	2023-12-04 09:35:44	2023-12-04 09:35:45	1701653747rRuR.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2497	\N	\N	2	2	2023-12-04 09:35:49	2023-12-04 09:35:51	1701653752rqW3.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2498	\N	\N	2	2	2023-12-04 09:35:59	2023-12-04 09:36:01	1701653762USj3.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2499	\N	\N	2	2	2023-12-04 09:36:09	2023-12-04 09:36:11	1701653771GXLy.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2500	\N	\N	2	1	2023-12-04 09:36:16	2023-12-04 09:36:17	1701653777tsaY.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2501	\N	\N	2	2	2023-12-04 09:36:21	2023-12-04 09:36:23	1701653784puV5.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2502	\N	\N	2	1	2023-12-04 09:36:29	2023-12-04 09:36:30	1701653791ypGG.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2503	\N	\N	2	2	2023-12-04 09:36:55	2023-12-04 09:36:57	17016538181sa3.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2504	\N	\N	2	1	2023-12-04 09:37:02	2023-12-04 09:37:03	1701653824tR9T.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2505	\N	\N	2	1	2023-12-04 09:37:08	2023-12-04 09:37:09	17016538290uPE.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2506	\N	\N	2	1	2023-12-04 09:37:13	2023-12-04 09:37:14	1701653835WMwP.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2507	\N	\N	2	2	2023-12-04 09:37:26	2023-12-04 09:37:28	17016538498Kee.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2508	\N	\N	2	2	2023-12-04 09:37:35	2023-12-04 09:37:37	170165385764rE.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2509	\N	\N	2	1	2023-12-04 09:37:53	2023-12-04 09:37:54	17016538758sYq.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2510	\N	\N	2	1	2023-12-04 09:38:00	2023-12-04 09:38:01	17016538829jXX.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2511	\N	\N	2	1	2023-12-04 09:38:08	2023-12-04 09:38:09	1701653890ljdt.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2512	\N	\N	2	2	2023-12-04 09:38:15	2023-12-04 09:38:17	1701653898G55P.mp3	\N		1	2023-12-04 09:40:03	2023-12-04 09:40:03	35
2513	\N	\N	2	\N	2023-12-04 13:27:59	2023-12-04 13:27:59	1701667680nKxl.mp3	\N		1	2023-12-04 13:30:02	2023-12-04 13:30:02	35
2514	\N	\N	2	2	2023-12-04 16:26:40	2023-12-04 16:26:42	17016784038zcE.mp3	\N		1	2023-12-04 16:30:03	2023-12-04 16:30:03	35
2515	\N	\N	2	3	2023-12-04 16:27:12	2023-12-04 16:27:15	1701678436Gp1H.mp3	\N		1	2023-12-04 16:30:03	2023-12-04 16:30:03	35
2516	\N	\N	2	3	2023-12-04 16:27:27	2023-12-04 16:27:30	17016784515g9L.mp3	\N		1	2023-12-04 16:30:03	2023-12-04 16:30:03	35
2517	\N	\N	2	2	2023-12-04 16:27:40	2023-12-04 16:27:42	1701678462k1yC.mp3	\N		1	2023-12-04 16:30:03	2023-12-04 16:30:03	35
2518	\N	\N	2	\N	2023-12-04 16:27:43	2023-12-04 16:27:43	1701678464vy5K.mp3	\N		1	2023-12-04 16:30:03	2023-12-04 16:30:03	35
2519	\N	\N	2	1	2023-12-04 16:27:46	2023-12-04 16:27:47	1701678468C9dC.mp3	\N		1	2023-12-04 16:30:03	2023-12-04 16:30:03	35
2520	\N	\N	2	\N	2023-12-04 16:28:01	2023-12-04 16:28:01	17016784821C7O.mp3	\N		1	2023-12-04 16:30:03	2023-12-04 16:30:03	35
2521	\N	\N	2	2	2023-12-04 16:28:12	2023-12-04 16:28:14	1701678494BXMp.mp3	\N		1	2023-12-04 16:30:03	2023-12-04 16:30:03	35
2522	\N	\N	2	1	2023-12-04 16:28:16	2023-12-04 16:28:17	1701678498zJuB.mp3	\N		1	2023-12-04 16:30:03	2023-12-04 16:30:03	35
2523	\N	\N	2	6	2023-12-04 16:28:20	2023-12-04 16:28:26	1701678507pyhr.mp3	\N		1	2023-12-04 16:30:03	2023-12-04 16:30:03	35
2524	\N	\N	2	4	2023-12-04 16:28:33	2023-12-04 16:28:37	1701678518qRHn.mp3	\N		1	2023-12-04 16:30:03	2023-12-04 16:30:03	35
2525	\N	\N	2	2	2023-12-04 16:28:47	2023-12-04 16:28:49	1701678530sIVM.mp3	\N		1	2023-12-04 16:30:03	2023-12-04 16:30:03	35
2526	\N	\N	2	1	2023-12-04 16:28:50	2023-12-04 16:28:51	1701678532HfQU.mp3	\N		1	2023-12-04 16:30:03	2023-12-04 16:30:03	35
2527	\N	\N	2	1	2023-12-04 16:28:54	2023-12-04 16:28:55	17016785365STl.mp3	\N		1	2023-12-04 16:30:03	2023-12-04 16:30:03	35
2528	\N	\N	2	1	2023-12-04 16:29:02	2023-12-04 16:29:03	170167854307ia.mp3	\N		1	2023-12-04 16:30:03	2023-12-04 16:30:03	35
2529	\N	\N	2	\N	2023-12-04 16:29:05	2023-12-04 16:29:05	17016785454LBw.mp3	\N		1	2023-12-04 16:30:03	2023-12-04 16:30:03	35
2530	\N	\N	2	\N	2023-12-04 16:29:25	2023-12-04 16:29:25	17016785660DR5.mp3	\N		1	2023-12-04 16:30:03	2023-12-04 16:30:03	35
2531	\N	\N	2	3	2023-12-04 16:29:37	2023-12-04 16:29:40	1701678581TS8C.mp3	\N		1	2023-12-04 16:30:03	2023-12-04 16:30:03	35
2532	\N	\N	2	\N	2023-12-04 16:30:58	2023-12-04 16:30:58	1701678659sR2T.mp3	\N		1	2023-12-04 16:40:03	2023-12-04 16:40:03	35
2533	\N	\N	2	\N	2023-12-04 16:39:57	2023-12-04 16:39:57	17016791980hc0.mp3	\N		1	2023-12-04 16:40:03	2023-12-04 16:40:03	35
2534	\N	\N	2	2	2023-12-04 16:40:14	2023-12-04 16:40:16	1701679216Vi2K.mp3	\N		1	2023-12-04 16:50:02	2023-12-04 16:50:02	35
2535	\N	\N	2	1	2023-12-04 16:48:49	2023-12-04 16:48:50	1701679731QzQI.mp3	\N		1	2023-12-04 16:50:02	2023-12-04 16:50:02	35
2536	\N	\N	2	1	2023-12-04 16:49:14	2023-12-04 16:49:15	170167975707Fs.mp3	\N		1	2023-12-04 16:50:02	2023-12-04 16:50:02	35
2537	\N	\N	2	2	2023-12-04 16:49:53	2023-12-04 16:49:55	1701679797DmNK.mp3	\N		1	2023-12-04 16:50:02	2023-12-04 16:50:02	35
2538	\N	\N	2	3	2023-12-04 16:52:16	2023-12-04 16:52:19	1701679939AvcL.mp3	\N		1	2023-12-04 17:00:02	2023-12-04 17:00:02	35
2539	\N	\N	2	1	2023-12-04 16:52:45	2023-12-04 16:52:46	1701679967fSPA.mp3	\N		1	2023-12-04 17:00:02	2023-12-04 17:00:02	35
2540	\N	\N	2	\N	2023-12-04 17:41:20	2023-12-04 17:41:20	1701682881AnK5.mp3	\N		1	2023-12-04 17:50:03	2023-12-04 17:50:03	35
2541	\N	\N	2	2	2023-12-04 17:41:24	2023-12-04 17:41:26	1701682887wsC2.mp3	\N		1	2023-12-04 17:50:03	2023-12-04 17:50:03	35
2542	\N	\N	2	1	2023-12-04 17:46:49	2023-12-04 17:46:50	1701683211wYxM.mp3	\N		1	2023-12-04 17:50:03	2023-12-04 17:50:03	35
2543	\N	\N	2	1	2023-12-04 17:50:14	2023-12-04 17:50:15	1701683415e8Cj.mp3	\N		1	2023-12-04 18:00:02	2023-12-04 18:00:02	35
2544	\N	\N	2	1	2023-12-04 17:52:43	2023-12-04 17:52:44	1701683565gzaM.mp3	\N		1	2023-12-04 18:00:02	2023-12-04 18:00:02	35
2545	\N	\N	2	2	2023-12-04 17:52:56	2023-12-04 17:52:58	1701683578Lw7l.mp3	\N		1	2023-12-04 18:00:02	2023-12-04 18:00:02	35
2546	\N	\N	2	2	2023-12-04 17:54:59	2023-12-04 17:55:01	1701683702tt2i.mp3	\N		1	2023-12-04 18:00:02	2023-12-04 18:00:02	35
2547	\N	\N	2	1	2023-12-04 17:55:54	2023-12-04 17:55:55	1701683756vbjk.mp3	\N		1	2023-12-04 18:00:02	2023-12-04 18:00:02	35
2548	\N	\N	2	2	2023-12-04 18:24:13	2023-12-04 18:24:15	1701685455gg40.mp3	\N		1	2023-12-04 18:30:03	2023-12-04 18:30:03	35
2549	\N	\N	2	1	2023-12-04 18:24:18	2023-12-04 18:24:19	1701685459egcq.mp3	\N		1	2023-12-04 18:30:03	2023-12-04 18:30:03	35
2550	\N	\N	2	1	2023-12-04 18:30:21	2023-12-04 18:30:22	170168582392ft.mp3	\N		1	2023-12-04 18:40:02	2023-12-04 18:40:02	35
2551	\N	\N	2	1	2023-12-04 18:30:25	2023-12-04 18:30:26	1701685827iecL.mp3	\N		1	2023-12-04 18:40:02	2023-12-04 18:40:02	35
2552	\N	\N	2	1	2023-12-04 18:30:33	2023-12-04 18:30:34	1701685835qB4i.mp3	\N		1	2023-12-04 18:40:02	2023-12-04 18:40:02	35
2553	\N	\N	2	4	2023-12-04 18:30:39	2023-12-04 18:30:43	1701685846WscX.mp3	\N		1	2023-12-04 18:40:02	2023-12-04 18:40:02	35
2554	\N	\N	2	4	2023-12-04 18:30:50	2023-12-04 18:30:54	1701685855gwre.mp3	\N		1	2023-12-04 18:40:02	2023-12-04 18:40:02	35
2555	\N	\N	2	2	2023-12-04 18:31:09	2023-12-04 18:31:11	1701685871VN3q.mp3	\N		1	2023-12-04 18:40:02	2023-12-04 18:40:02	35
2556	\N	\N	2	7	2023-12-04 18:31:28	2023-12-04 18:31:35	1701685896KBm4.mp3	\N		1	2023-12-04 18:40:02	2023-12-04 18:40:02	35
2557	\N	\N	2	3	2023-12-04 18:31:36	2023-12-04 18:31:39	170168590065gV.mp3	\N		1	2023-12-04 18:40:02	2023-12-04 18:40:02	35
2558	\N	\N	2	6	2023-12-04 18:31:43	2023-12-04 18:31:49	1701685914T0Po.mp3	\N		1	2023-12-04 18:40:02	2023-12-04 18:40:02	35
2559	\N	\N	2	4	2023-12-04 18:31:51	2023-12-04 18:31:55	1701685917KIdd.mp3	\N		1	2023-12-04 18:40:02	2023-12-04 18:40:02	35
2560	\N	\N	2	2	2023-12-04 18:32:00	2023-12-04 18:32:02	1701685923TFG1.mp3	\N		1	2023-12-04 18:40:02	2023-12-04 18:40:02	35
2561	\N	\N	2	3	2023-12-04 18:32:08	2023-12-04 18:32:11	17016859328k19.mp3	\N		1	2023-12-04 18:40:02	2023-12-04 18:40:02	35
2562	\N	\N	2	1	2023-12-04 18:35:21	2023-12-04 18:35:22	1701686123kBWT.mp3	\N		1	2023-12-04 18:40:02	2023-12-04 18:40:02	35
2563	\N	\N	2	3	2023-12-04 18:35:27	2023-12-04 18:35:30	1701686131Y3ED.mp3	\N		1	2023-12-04 18:40:02	2023-12-04 18:40:02	35
2564	\N	\N	2	8	2023-12-04 18:35:32	2023-12-04 18:35:40	1701686141xWrg.mp3	\N		1	2023-12-04 18:40:02	2023-12-04 18:40:02	35
2565	\N	\N	2	4	2023-12-04 18:36:02	2023-12-04 18:36:06	1701686166LSWs.mp3	\N		1	2023-12-04 18:40:02	2023-12-04 18:40:02	35
2566	\N	\N	2	6	2023-12-04 18:36:08	2023-12-04 18:36:14	17016861745xfr.mp3	\N		1	2023-12-04 18:40:02	2023-12-04 18:40:02	35
2567	\N	\N	2	2	2023-12-04 18:36:24	2023-12-04 18:36:26	1701686187tAtk.mp3	\N		1	2023-12-04 18:40:02	2023-12-04 18:40:02	35
2568	\N	\N	2	5	2023-12-04 18:36:40	2023-12-04 18:36:45	1701686205QNOP.mp3	\N		1	2023-12-04 18:40:02	2023-12-04 18:40:02	35
2569	\N	\N	2	1	2023-12-05 11:39:46	2023-12-05 11:39:47	17017475876WRi.mp3	\N		1	2023-12-05 11:40:03	2023-12-05 11:40:03	35
2570	\N	\N	2	\N	2023-12-05 12:25:45	2023-12-05 12:25:45	1701750346BeUZ.mp3	\N		1	2023-12-05 12:30:02	2023-12-05 12:30:02	35
2571	\N	\N	2	2	2023-12-05 12:31:39	2023-12-05 12:31:41	1701750702ms1G.mp3	\N		1	2023-12-05 12:40:03	2023-12-05 12:40:03	35
2572	\N	\N	2	1	2023-12-05 12:31:44	2023-12-05 12:31:45	1701750706n4uF.mp3	\N		1	2023-12-05 12:40:03	2023-12-05 12:40:03	35
2573	\N	\N	2	\N	2023-12-05 13:35:05	2023-12-05 13:35:05	1701754506ZiFz.mp3	\N		1	2023-12-05 13:40:02	2023-12-05 13:40:02	35
2574	\N	\N	2	\N	2023-12-05 13:35:26	2023-12-05 13:35:26	17017545279E9Z.mp3	\N		1	2023-12-05 13:40:02	2023-12-05 13:40:02	35
2575	\N	\N	2	\N	2023-12-05 13:35:27	2023-12-05 13:35:27	1701754528O5MK.mp3	\N		1	2023-12-05 13:40:02	2023-12-05 13:40:02	35
2576	\N	\N	2	\N	2023-12-05 13:35:39	2023-12-05 13:35:39	1701754540UrrN.mp3	\N		1	2023-12-05 13:40:02	2023-12-05 13:40:02	35
2577	\N	\N	2	\N	2023-12-05 13:35:43	2023-12-05 13:35:43	1701754544CPVA.mp3	\N		1	2023-12-05 13:40:02	2023-12-05 13:40:02	35
2578	\N	\N	2	\N	2023-12-05 13:35:46	2023-12-05 13:35:46	1701754547Khxq.mp3	\N		1	2023-12-05 13:40:02	2023-12-05 13:40:02	35
2579	\N	\N	2	\N	2023-12-05 13:35:47	2023-12-05 13:35:47	1701754549l07A.mp3	\N		1	2023-12-05 13:40:02	2023-12-05 13:40:02	35
2580	\N	\N	2	\N	2023-12-05 13:35:49	2023-12-05 13:35:49	1701754550rOnm.mp3	\N		1	2023-12-05 13:40:02	2023-12-05 13:40:02	35
2581	\N	\N	2	2	2023-12-05 13:35:50	2023-12-05 13:35:52	17017545533ZuV.mp3	\N		1	2023-12-05 13:40:02	2023-12-05 13:40:02	35
2582	\N	\N	2	\N	2023-12-05 13:35:54	2023-12-05 13:35:54	1701754555LyPD.mp3	\N		1	2023-12-05 13:40:02	2023-12-05 13:40:02	35
2583	\N	\N	2	5	2023-12-05 13:35:55	2023-12-05 13:36:00	1701754560widr.mp3	\N		1	2023-12-05 13:40:02	2023-12-05 13:40:02	35
2584	\N	\N	2	\N	2023-12-05 13:36:07	2023-12-05 13:36:07	1701754568W6dZ.mp3	\N		1	2023-12-05 13:40:02	2023-12-05 13:40:02	35
2585	\N	\N	2	\N	2023-12-05 13:36:10	2023-12-05 13:36:10	1701754571OgG1.mp3	\N		1	2023-12-05 13:40:02	2023-12-05 13:40:02	35
2586	\N	\N	2	1	2023-12-05 13:36:13	2023-12-05 13:36:14	1701754575iLM5.mp3	\N		1	2023-12-05 13:40:02	2023-12-05 13:40:02	35
2587	\N	\N	2	1	2023-12-05 13:36:15	2023-12-05 13:36:16	170175457751TL.mp3	\N		1	2023-12-05 13:40:02	2023-12-05 13:40:02	35
2588	\N	\N	2	\N	2023-12-05 13:36:16	2023-12-05 13:36:16	1701754577mjNt.mp3	\N		1	2023-12-05 13:40:02	2023-12-05 13:40:02	35
2589	\N	\N	2	\N	2023-12-05 13:36:42	2023-12-05 13:36:42	1701754603kUwr.mp3	\N		1	2023-12-05 13:40:02	2023-12-05 13:40:02	35
2590	\N	\N	2	1	2023-12-05 13:36:43	2023-12-05 13:36:44	1701754604i6p7.mp3	\N		1	2023-12-05 13:40:02	2023-12-05 13:40:02	35
2591	\N	\N	2	\N	2023-12-05 13:36:46	2023-12-05 13:36:46	1701754607yW33.mp3	\N		1	2023-12-05 13:40:02	2023-12-05 13:40:02	35
2592	\N	\N	2	\N	2023-12-05 13:36:48	2023-12-05 13:36:48	1701754609j4oA.mp3	\N		1	2023-12-05 13:40:02	2023-12-05 13:40:02	35
2593	\N	\N	2	2	2023-12-05 13:36:53	2023-12-05 13:36:55	1701754616a91e.mp3	\N		1	2023-12-05 13:40:02	2023-12-05 13:40:02	35
2594	\N	\N	2	1	2023-12-05 13:36:57	2023-12-05 13:36:58	1701754618GCf2.mp3	\N		1	2023-12-05 13:40:02	2023-12-05 13:40:02	35
2595	\N	\N	2	2	2023-12-05 13:37:00	2023-12-05 13:37:02	1701754622yf6q.mp3	\N		1	2023-12-05 13:40:02	2023-12-05 13:40:02	35
2596	\N	\N	2	\N	2023-12-05 13:37:03	2023-12-05 13:37:03	1701754624TPjM.mp3	\N		1	2023-12-05 13:40:02	2023-12-05 13:40:02	35
2597	\N	\N	2	\N	2023-12-05 13:37:05	2023-12-05 13:37:05	1701754626rLwl.mp3	\N		1	2023-12-05 13:40:02	2023-12-05 13:40:02	35
2598	\N	\N	2	\N	2023-12-05 13:37:06	2023-12-05 13:37:06	17017546266oMN.mp3	\N		1	2023-12-05 13:40:02	2023-12-05 13:40:02	35
2599	\N	\N	2	\N	2023-12-05 13:37:07	2023-12-05 13:37:07	1701754628hA3f.mp3	\N		1	2023-12-05 13:40:02	2023-12-05 13:40:02	35
2600	\N	\N	2	1	2023-12-05 13:37:08	2023-12-05 13:37:09	1701754629dRXj.mp3	\N		1	2023-12-05 13:40:02	2023-12-05 13:40:02	35
2601	\N	\N	2	1	2023-12-05 13:37:09	2023-12-05 13:37:10	1701754631Nlze.mp3	\N		1	2023-12-05 13:40:02	2023-12-05 13:40:02	35
2602	\N	\N	2	\N	2023-12-05 13:37:11	2023-12-05 13:37:11	170175463287H4.mp3	\N		1	2023-12-05 13:40:02	2023-12-05 13:40:02	35
2603	\N	\N	2	1	2023-12-05 13:37:12	2023-12-05 13:37:13	1701754634VRPi.mp3	\N		1	2023-12-05 13:40:02	2023-12-05 13:40:02	35
2604	\N	\N	2	1	2023-12-05 13:37:13	2023-12-05 13:37:14	1701754635otcX.mp3	\N		1	2023-12-05 13:40:02	2023-12-05 13:40:02	35
2605	\N	\N	2	\N	2023-12-05 13:37:15	2023-12-05 13:37:15	1701754636xHnB.mp3	\N		1	2023-12-05 13:40:02	2023-12-05 13:40:02	35
2606	\N	\N	2	\N	2023-12-05 13:37:16	2023-12-05 13:37:16	1701754636mICk.mp3	\N		1	2023-12-05 13:40:02	2023-12-05 13:40:02	35
2607	\N	\N	2	\N	2023-12-05 13:37:17	2023-12-05 13:37:17	1701754638V61q.mp3	\N		1	2023-12-05 13:40:02	2023-12-05 13:40:02	35
2608	\N	\N	2	1	2023-12-05 13:37:18	2023-12-05 13:37:19	1701754639xakI.mp3	\N		1	2023-12-05 13:40:02	2023-12-05 13:40:02	35
2609	\N	\N	2	\N	2023-12-05 17:18:03	2023-12-05 17:18:03	1701767883l2iL.mp3	\N		1	2023-12-05 17:20:02	2023-12-05 17:20:02	35
2610	\N	\N	2	\N	2023-12-05 17:18:04	2023-12-05 17:18:04	170176788414FO.mp3	\N		1	2023-12-05 17:20:02	2023-12-05 17:20:02	35
2611	\N	\N	2	2	2023-12-05 17:18:08	2023-12-05 17:18:10	1701767891sMlI.mp3	\N		1	2023-12-05 17:20:02	2023-12-05 17:20:02	35
2612	\N	\N	2	\N	2023-12-05 17:22:31	2023-12-05 17:22:31	1701768152aesq.mp3	\N		1	2023-12-05 17:30:02	2023-12-05 17:30:02	35
2613	\N	\N	2	1	2023-12-07 09:58:43	2023-12-07 09:58:44	1701914324bF2z.mp3	\N		1	2023-12-07 10:00:03	2023-12-07 10:00:03	35
2614	\N	\N	2	\N	2023-12-07 09:58:44	2023-12-07 09:58:44	1701914324UQjC.mp3	\N		1	2023-12-07 10:00:03	2023-12-07 10:00:03	35
2615	\N	\N	2	1	2023-12-07 10:05:35	2023-12-07 10:05:36	1701914736K9cQ.mp3	\N		1	2023-12-07 10:10:02	2023-12-07 10:10:02	35
2616	\N	\N	2	\N	2023-12-07 10:10:48	2023-12-07 10:10:48	1701915049BLaa.mp3	\N		1	2023-12-07 10:20:02	2023-12-07 10:20:02	35
2617	\N	\N	2	10	2023-12-07 10:11:02	2023-12-07 10:11:12	1701915073Chp4.mp3	\N		1	2023-12-07 10:20:02	2023-12-07 10:20:02	35
2618	\N	\N	2	6	2023-12-07 10:11:25	2023-12-07 10:11:31	17019150929lQT.mp3	\N		1	2023-12-07 10:20:02	2023-12-07 10:20:02	35
2619	\N	\N	2	4	2023-12-07 10:11:38	2023-12-07 10:11:42	1701915102fHuP.mp3	\N		1	2023-12-07 10:20:02	2023-12-07 10:20:02	35
2620	\N	\N	2	1	2023-12-07 10:11:51	2023-12-07 10:11:52	1701915112X6M7.mp3	\N		1	2023-12-07 10:20:02	2023-12-07 10:20:02	35
2621	\N	\N	2	2	2023-12-07 10:11:54	2023-12-07 10:11:56	1701915116LnZs.mp3	\N		1	2023-12-07 10:20:02	2023-12-07 10:20:02	35
2622	\N	\N	2	5	2023-12-07 10:12:02	2023-12-07 10:12:07	1701915128oZuh.mp3	\N		1	2023-12-07 10:20:02	2023-12-07 10:20:02	35
2623	\N	\N	2	3	2023-12-07 10:12:08	2023-12-07 10:12:11	1701915131prDf.mp3	\N		1	2023-12-07 10:20:02	2023-12-07 10:20:02	35
2624	\N	\N	2	\N	2023-12-07 10:12:14	2023-12-07 10:12:14	1701915140uWIN.mp3	\N		1	2023-12-07 10:20:02	2023-12-07 10:20:02	35
2625	\N	\N	2	\N	2023-12-07 10:13:19	2023-12-07 10:13:19	17019152009r4F.mp3	\N		1	2023-12-07 10:20:02	2023-12-07 10:20:02	35
2626	\N	\N	2	5	2023-12-07 10:13:20	2023-12-07 10:13:25	1701915206nHkj.mp3	\N		1	2023-12-07 10:20:02	2023-12-07 10:20:02	35
2627	\N	\N	2	2	2023-12-07 10:13:37	2023-12-07 10:13:39	1701915220WXXv.mp3	\N		1	2023-12-07 10:20:02	2023-12-07 10:20:02	35
2628	\N	\N	2	2	2023-12-07 10:13:42	2023-12-07 10:13:44	1701915225umsj.mp3	\N		1	2023-12-07 10:20:02	2023-12-07 10:20:02	35
2629	\N	\N	2	13	2023-12-07 10:13:45	2023-12-07 10:13:58	1701915239wsF6.mp3	\N		1	2023-12-07 10:20:02	2023-12-07 10:20:02	35
2630	\N	\N	2	\N	2023-12-07 10:14:12	2023-12-07 10:14:12	1701915253Pec7.mp3	\N		1	2023-12-07 10:20:02	2023-12-07 10:20:02	35
2631	\N	\N	2	14	2023-12-07 10:14:14	2023-12-07 10:14:28	1701915269YLoM.mp3	\N		1	2023-12-07 10:20:02	2023-12-07 10:20:02	35
2632	\N	\N	2	4	2023-12-07 10:14:30	2023-12-07 10:14:34	1701915274XGwK.mp3	\N		1	2023-12-07 10:20:02	2023-12-07 10:20:02	35
2633	\N	\N	2	1	2023-12-07 10:16:11	2023-12-07 10:16:12	1701915373btOm.mp3	\N		1	2023-12-07 10:20:02	2023-12-07 10:20:02	35
2634	\N	\N	2	1	2023-12-07 10:16:13	2023-12-07 10:16:14	1701915375dFsH.mp3	\N		1	2023-12-07 10:20:02	2023-12-07 10:20:02	35
2635	\N	\N	2	1	2023-12-07 10:16:18	2023-12-07 10:16:19	1701915379Q8Bz.mp3	\N		1	2023-12-07 10:20:02	2023-12-07 10:20:02	35
2636	\N	\N	2	1	2023-12-07 10:16:20	2023-12-07 10:16:21	17019153825DK7.mp3	\N		1	2023-12-07 10:20:02	2023-12-07 10:20:02	35
2637	\N	\N	2	3	2023-12-07 10:16:48	2023-12-07 10:16:51	17019154112KDp.mp3	\N		1	2023-12-07 10:20:02	2023-12-07 10:20:02	35
2638	\N	\N	2	1	2023-12-07 10:16:52	2023-12-07 10:16:53	1701915414OiQu.mp3	\N		1	2023-12-07 10:20:02	2023-12-07 10:20:02	35
2639	\N	\N	2	2	2023-12-07 10:16:55	2023-12-07 10:16:57	1701915417BiQw.mp3	\N		1	2023-12-07 10:20:02	2023-12-07 10:20:02	35
2640	\N	\N	2	2	2023-12-07 10:17:13	2023-12-07 10:17:15	1701915436CRnk.mp3	\N		1	2023-12-07 10:20:02	2023-12-07 10:20:02	35
2641	\N	\N	2	2	2023-12-07 10:17:17	2023-12-07 10:17:19	1701915440XruM.mp3	\N		1	2023-12-07 10:20:02	2023-12-07 10:20:02	35
2642	\N	\N	2	3	2023-12-07 10:18:10	2023-12-07 10:18:13	1701915494Zd5T.mp3	\N		1	2023-12-07 10:20:02	2023-12-07 10:20:02	35
2643	\N	\N	2	3	2023-12-07 10:18:21	2023-12-07 10:18:24	1701915504b7Gw.mp3	\N		1	2023-12-07 10:20:02	2023-12-07 10:20:02	35
2644	\N	\N	2	1	2023-12-07 10:18:48	2023-12-07 10:18:49	17019155305Rmu.mp3	\N		1	2023-12-07 10:20:02	2023-12-07 10:20:02	35
2645	\N	\N	2	2	2023-12-07 10:20:47	2023-12-07 10:20:49	1701915650nk7W.mp3	\N		1	2023-12-07 10:30:02	2023-12-07 10:30:02	35
2646	\N	\N	2	2	2023-12-07 10:21:09	2023-12-07 10:21:11	1701915672OFhN.mp3	\N		1	2023-12-07 10:30:02	2023-12-07 10:30:02	35
2647	\N	\N	2	1003	2023-12-07 10:11:13	2023-12-07 10:27:56	1701916080keL9.mp3	\N		1	2023-12-07 10:30:02	2023-12-07 10:30:02	35
2648	\N	\N	2	\N	2023-12-07 11:24:03	2023-12-07 11:24:03	1701919443txiW.mp3	\N		1	2023-12-07 11:30:02	2023-12-07 11:30:02	35
2649	\N	\N	2	2	2023-12-07 11:26:03	2023-12-07 11:26:05	1701919566H3YU.mp3	\N		1	2023-12-07 11:30:02	2023-12-07 11:30:02	35
2650	\N	\N	2	\N	2023-12-07 13:29:56	2023-12-07 13:29:56	1701926996pKgg.mp3	\N		1	2023-12-07 13:30:02	2023-12-07 13:30:02	35
2651	\N	\N	2	\N	2023-12-07 13:30:08	2023-12-07 13:30:08	1701927008CH5H.mp3	\N		1	2023-12-07 13:40:03	2023-12-07 13:40:03	35
2652	\N	\N	2	185344	2023-12-05 12:25:45	2023-12-07 15:54:49	1701935692PyFq.mp3	\N		1	2023-12-07 16:00:02	2023-12-07 16:00:02	35
2653	\N	\N	2	185070	2023-12-05 12:31:39	2023-12-07 15:56:09	1701935772sbxY.mp3	\N		1	2023-12-07 16:00:02	2023-12-07 16:00:02	35
2654	\N	\N	2	1	2023-12-07 15:59:41	2023-12-07 15:59:42	1701935982tHBQ.mp3	\N		1	2023-12-07 16:00:02	2023-12-07 16:00:02	35
2655	\N	\N	2	\N	2023-12-07 16:00:57	2023-12-07 16:00:57	1701936058yBQo.mp3	\N		1	2023-12-07 16:10:03	2023-12-07 16:10:03	35
2656	\N	\N	2	\N	2023-12-07 16:01:12	2023-12-07 16:01:12	1701936073jilX.mp3	\N		1	2023-12-07 16:10:03	2023-12-07 16:10:03	35
2657	\N	\N	2	182147	2023-12-05 13:35:27	2023-12-07 16:11:14	1701936677wW8O.mp3	\N		1	2023-12-07 16:20:03	2023-12-07 16:20:03	35
2658	\N	\N	2	182616	2023-12-05 13:36:15	2023-12-07 16:19:51	1701937194Kt13.mp3	\N		1	2023-12-07 16:20:03	2023-12-07 16:20:03	35
2659	\N	\N	2	182819	2023-12-05 13:36:51	2023-12-07 16:23:50	17019374356kmu.mp3	\N		1	2023-12-07 16:30:02	2023-12-07 16:30:02	35
2660	\N	\N	2	\N	2023-12-08 14:35:28	2023-12-08 14:35:28	1702017329ZHVL.mp3	\N		1	2023-12-08 14:40:02	2023-12-08 14:40:02	35
2661	\N	\N	2	\N	2023-12-08 16:20:13	2023-12-08 16:20:13	1702023613aSvn.mp3	\N		1	2023-12-08 16:30:02	2023-12-08 16:30:02	35
2662	\N	\N	2	\N	2023-12-08 16:21:17	2023-12-08 16:21:17	1702023677MM8d.mp3	\N		1	2023-12-08 16:30:02	2023-12-08 16:30:02	35
2664	\N	\N	2	5	2023-12-12 13:15:17	2023-12-12 13:15:22	1702358122XY1v.mp3	\N		1	2023-12-12 13:20:02	2023-12-12 13:20:02	35
2665	\N	\N	2	1	2023-12-12 13:15:30	2023-12-12 13:15:31	1702358132SDox.mp3	\N		1	2023-12-12 13:20:02	2023-12-12 13:20:02	35
2666	\N	\N	2	2	2023-12-12 13:16:37	2023-12-12 13:16:39	1702358200SOMG.mp3	\N		1	2023-12-12 13:20:02	2023-12-12 13:20:02	35
2667	\N	\N	2	2	2023-12-12 13:16:54	2023-12-12 13:16:56	1702358217dyVU.mp3	\N		1	2023-12-12 13:20:02	2023-12-12 13:20:02	35
2668	\N	\N	2	3	2023-12-12 13:17:23	2023-12-12 13:17:26	17023582468pJA.mp3	\N		1	2023-12-12 13:20:02	2023-12-12 13:20:02	35
2669	\N	\N	2	2	2023-12-12 13:28:28	2023-12-12 13:28:30	1702358910Nq41.mp3	\N		1	2023-12-12 13:30:03	2023-12-12 13:30:03	35
2670	\N	\N	2	\N	2023-12-12 13:57:04	2023-12-12 13:57:04	1702360625DM5w.mp3	\N		1	2023-12-12 14:00:02	2023-12-12 14:00:02	35
2671	\N	\N	2	4	2023-12-12 13:57:04	2023-12-12 13:57:08	1702360629x51D.mp3	\N		1	2023-12-12 14:00:02	2023-12-12 14:00:02	35
2672	\N	\N	2	3	2023-12-12 13:57:17	2023-12-12 13:57:20	1702360640uqTR.mp3	\N		1	2023-12-12 14:00:02	2023-12-12 14:00:02	35
2673	\N	\N	2	\N	2023-12-12 16:20:34	2023-12-12 16:20:34	1702369235pBQx.mp3	\N		1	2023-12-12 16:30:03	2023-12-12 16:30:03	35
2674	\N	\N	2	4	2023-12-12 16:20:46	2023-12-12 16:20:50	17023692504K3c.mp3	\N		1	2023-12-12 16:30:03	2023-12-12 16:30:03	35
2675	\N	\N	2	3	2023-12-12 16:21:16	2023-12-12 16:21:19	17023692795aBn.mp3	\N		1	2023-12-12 16:30:03	2023-12-12 16:30:03	35
2676	\N	\N	2	2	2023-12-12 16:21:32	2023-12-12 16:21:34	1702369295ssAt.mp3	\N		1	2023-12-12 16:30:03	2023-12-12 16:30:03	35
2677	\N	\N	2	2	2023-12-12 16:21:43	2023-12-12 16:21:45	1702369306sbf1.mp3	\N		1	2023-12-12 16:30:03	2023-12-12 16:30:03	35
2678	\N	\N	2	3	2023-12-12 16:22:22	2023-12-12 16:22:25	17023693463YD5.mp3	\N		1	2023-12-12 16:30:03	2023-12-12 16:30:03	35
2679	\N	\N	2	4	2023-12-12 16:48:23	2023-12-12 16:48:27	1702370908aVwk.mp3	\N		1	2023-12-12 16:50:02	2023-12-12 16:50:02	35
2680	\N	\N	2	\N	2023-12-12 16:49:05	2023-12-12 16:49:05	1702370945WuLl.mp3	\N		1	2023-12-12 16:50:02	2023-12-12 16:50:02	35
2681	\N	\N	2	3	2023-12-12 16:49:06	2023-12-12 16:49:09	1702370949kjSQ.mp3	\N		1	2023-12-12 16:50:02	2023-12-12 16:50:02	35
2682	\N	\N	2	2	2023-12-13 09:17:48	2023-12-13 09:17:50	1702430271V5QQ.mp3	\N		1	2023-12-13 09:20:02	2023-12-13 09:20:02	35
2683	\N	\N	2	2	2023-12-13 09:46:06	2023-12-13 09:46:08	17024319693zgr.mp3	\N		1	2023-12-13 09:50:02	2023-12-13 09:50:02	35
2684	\N	\N	2	2	2023-12-13 09:46:11	2023-12-13 09:46:13	1702431974QKCK.mp3	\N		1	2023-12-13 09:50:02	2023-12-13 09:50:02	35
2685	\N	\N	2	3	2023-12-13 09:46:20	2023-12-13 09:46:23	1702431983AOca.mp3	\N		1	2023-12-13 09:50:02	2023-12-13 09:50:02	35
2686	\N	\N	2	4	2023-12-13 09:46:32	2023-12-13 09:46:36	1702431997kgQm.mp3	\N		1	2023-12-13 09:50:02	2023-12-13 09:50:02	35
2687	\N	\N	2	2	2023-12-13 09:46:57	2023-12-13 09:46:59	1702432019btlg.mp3	\N		1	2023-12-13 09:50:02	2023-12-13 09:50:02	35
2688	\N	\N	2	3	2023-12-13 09:47:09	2023-12-13 09:47:12	1702432033iqiX.mp3	\N		1	2023-12-13 09:50:02	2023-12-13 09:50:02	35
2689	\N	\N	2	4	2023-12-13 09:48:17	2023-12-13 09:48:21	1702432102ionW.mp3	\N		1	2023-12-13 09:50:02	2023-12-13 09:50:02	35
2690	\N	\N	2	3	2023-12-13 10:05:50	2023-12-13 10:05:53	1702433153E6jz.mp3	\N		1	2023-12-13 10:10:02	2023-12-13 10:10:02	35
2691	\N	\N	2	1	2023-12-13 10:06:02	2023-12-13 10:06:03	1702433163hFrq.mp3	\N		1	2023-12-13 10:10:02	2023-12-13 10:10:02	35
2692	\N	\N	2	3	2023-12-13 10:06:36	2023-12-13 10:06:39	1702433200ekR3.mp3	\N		1	2023-12-13 10:10:02	2023-12-13 10:10:02	35
2693	\N	\N	2	1	2023-12-13 10:08:13	2023-12-13 10:08:14	1702433295hYEp.mp3	\N		1	2023-12-13 10:10:02	2023-12-13 10:10:02	35
2694	\N	\N	2	\N	2023-12-13 10:08:48	2023-12-13 10:08:48	1702433329bHqr.mp3	\N		1	2023-12-13 10:10:02	2023-12-13 10:10:02	35
2695	\N	\N	2	\N	2023-12-13 10:09:40	2023-12-13 10:09:40	1702433381BJJ0.mp3	\N		1	2023-12-13 10:10:02	2023-12-13 10:10:02	35
2696	\N	\N	2	\N	2023-12-13 10:10:13	2023-12-13 10:10:13	1702433413P0Vo.mp3	\N		1	2023-12-13 10:20:03	2023-12-13 10:20:03	35
2697	\N	\N	2	4	2023-12-13 13:24:03	2023-12-13 13:24:07	1702445048QWao.mp3	\N		1	2023-12-13 13:30:03	2023-12-13 13:30:03	35
2698	\N	\N	2	2	2023-12-13 16:39:19	2023-12-13 16:39:21	1702456762RjDz.mp3	\N		1	2023-12-13 16:40:03	2023-12-13 16:40:03	35
2699	\N	\N	2	1	2023-12-13 16:39:39	2023-12-13 16:39:40	1702456781v0uj.mp3	\N		1	2023-12-13 16:40:03	2023-12-13 16:40:03	35
2700	\N	\N	2	2	2023-12-13 16:39:42	2023-12-13 16:39:44	17024567852hYq.mp3	\N		1	2023-12-13 16:40:03	2023-12-13 16:40:03	35
2701	\N	\N	2	1	2023-12-13 16:39:48	2023-12-13 16:39:49	1702456790dzA9.mp3	\N		1	2023-12-13 16:40:03	2023-12-13 16:40:03	35
2702	\N	\N	2	1	2023-12-13 16:39:52	2023-12-13 16:39:53	1702456793ELou.mp3	\N		1	2023-12-13 16:40:03	2023-12-13 16:40:03	35
2703	\N	\N	2	1	2023-12-13 16:40:00	2023-12-13 16:40:01	1702456801ANob.mp3	\N		1	2023-12-13 16:40:03	2023-12-13 16:40:03	35
2704	\N	\N	2	6	2023-12-13 16:40:09	2023-12-13 16:40:15	170245681682hB.mp3	\N		1	2023-12-13 16:50:02	2023-12-13 16:50:02	35
2705	\N	\N	2	\N	2023-12-13 16:40:28	2023-12-13 16:40:28	1702456829zIjx.mp3	\N		1	2023-12-13 16:50:02	2023-12-13 16:50:02	35
2706	\N	\N	2	1	2023-12-13 16:40:32	2023-12-13 16:40:33	1702456834nB6t.mp3	\N		1	2023-12-13 16:50:02	2023-12-13 16:50:02	35
2707	\N	\N	2	1	2023-12-13 16:40:48	2023-12-13 16:40:49	1702456850XKUT.mp3	\N		1	2023-12-13 16:50:02	2023-12-13 16:50:02	35
2708	\N	\N	2	1	2023-12-13 16:40:54	2023-12-13 16:40:55	1702456855fekt.mp3	\N		1	2023-12-13 16:50:02	2023-12-13 16:50:02	35
2709	\N	\N	2	2	2023-12-13 16:40:55	2023-12-13 16:40:57	1702456857eT2d.mp3	\N		1	2023-12-13 16:50:02	2023-12-13 16:50:02	35
2710	\N	\N	2	4	2023-12-13 16:40:59	2023-12-13 16:41:03	17024568644hGy.mp3	\N		1	2023-12-13 16:50:02	2023-12-13 16:50:02	35
2711	\N	\N	2	2	2023-12-13 16:41:28	2023-12-13 16:41:30	1702456891lnob.mp3	\N		1	2023-12-13 16:50:02	2023-12-13 16:50:02	35
2712	\N	\N	2	3	2023-12-13 16:41:32	2023-12-13 16:41:35	1702456896Rpug.mp3	\N		1	2023-12-13 16:50:02	2023-12-13 16:50:02	35
2713	\N	\N	2	\N	2023-12-13 16:41:39	2023-12-13 16:41:39	1702456899BK3L.mp3	\N		1	2023-12-13 16:50:02	2023-12-13 16:50:02	35
2714	\N	\N	2	5	2023-12-13 16:41:42	2023-12-13 16:41:47	1702456908rXTy.mp3	\N		1	2023-12-13 16:50:02	2023-12-13 16:50:02	35
2715	\N	\N	2	4	2023-12-13 16:41:51	2023-12-13 16:41:55	1702456915njSL.mp3	\N		1	2023-12-13 16:50:02	2023-12-13 16:50:02	35
2716	\N	\N	2	4	2023-12-13 16:42:02	2023-12-13 16:42:06	1702456927y6Yu.mp3	\N		1	2023-12-13 16:50:02	2023-12-13 16:50:02	35
2717	\N	\N	2	4	2023-12-13 16:42:11	2023-12-13 16:42:15	1702456936bouf.mp3	\N		1	2023-12-13 16:50:02	2023-12-13 16:50:02	35
2718	\N	\N	2	3	2023-12-13 16:42:58	2023-12-13 16:43:01	1702456981xsYV.mp3	\N		1	2023-12-13 16:50:02	2023-12-13 16:50:02	35
2719	\N	\N	2	4	2023-12-13 16:43:07	2023-12-13 16:43:11	1702456992QzwM.mp3	\N		1	2023-12-13 16:50:02	2023-12-13 16:50:02	35
2720	\N	\N	2	3	2023-12-13 16:43:14	2023-12-13 16:43:17	1702456997c1pi.mp3	\N		1	2023-12-13 16:50:02	2023-12-13 16:50:02	35
2721	\N	\N	2	\N	2023-12-13 16:43:23	2023-12-13 16:43:23	1702457003gjyO.mp3	\N		1	2023-12-13 16:50:02	2023-12-13 16:50:02	35
2722	\N	\N	2	2	2023-12-13 16:43:29	2023-12-13 16:43:31	17024570125qD2.mp3	\N		1	2023-12-13 16:50:02	2023-12-13 16:50:02	35
2723	\N	\N	2	4	2023-12-13 16:43:41	2023-12-13 16:43:45	1702457026Ug5k.mp3	\N		1	2023-12-13 16:50:02	2023-12-13 16:50:02	35
2724	\N	\N	2	1	2023-12-13 16:44:06	2023-12-13 16:44:07	1702457048glGc.mp3	\N		1	2023-12-13 16:50:02	2023-12-13 16:50:02	35
2725	\N	\N	2	\N	2023-12-13 16:44:10	2023-12-13 16:44:10	1702457051nA1s.mp3	\N		1	2023-12-13 16:50:02	2023-12-13 16:50:02	35
2726	\N	\N	2	1	2023-12-13 16:44:16	2023-12-13 16:44:17	17024570581ITn.mp3	\N		1	2023-12-13 16:50:02	2023-12-13 16:50:02	35
2727	\N	\N	2	1	2023-12-13 16:44:19	2023-12-13 16:44:20	1702457061dGs0.mp3	\N		1	2023-12-13 16:50:02	2023-12-13 16:50:02	35
2728	\N	\N	2	\N	2023-12-13 16:44:28	2023-12-13 16:44:28	17024570692rSq.mp3	\N		1	2023-12-13 16:50:02	2023-12-13 16:50:02	35
2729	\N	\N	2	4	2023-12-13 16:44:53	2023-12-13 16:44:57	1702457097mO3p.mp3	\N		1	2023-12-13 16:50:02	2023-12-13 16:50:02	35
2730	\N	\N	2	4	2023-12-13 16:45:09	2023-12-13 16:45:13	1702457114PyNu.mp3	\N		1	2023-12-13 16:50:02	2023-12-13 16:50:02	35
2731	\N	\N	2	2	2023-12-13 16:45:26	2023-12-13 16:45:28	1702457129mjpo.mp3	\N		1	2023-12-13 16:50:02	2023-12-13 16:50:02	35
2732	\N	\N	2	2	2023-12-13 16:45:39	2023-12-13 16:45:41	17024571429Ij2.mp3	\N		1	2023-12-13 16:50:02	2023-12-13 16:50:02	35
2733	\N	\N	2	2	2023-12-13 16:46:07	2023-12-13 16:46:09	1702457170dDq7.mp3	\N		1	2023-12-13 16:50:02	2023-12-13 16:50:02	35
2734	\N	\N	2	3	2023-12-13 16:46:26	2023-12-13 16:46:29	17024571902IrF.mp3	\N		1	2023-12-13 16:50:02	2023-12-13 16:50:02	35
2735	\N	\N	2	2	2023-12-13 16:46:51	2023-12-13 16:46:53	1702457214YBzM.mp3	\N		1	2023-12-13 16:50:02	2023-12-13 16:50:02	35
2736	\N	\N	2	10	2023-12-13 16:47:15	2023-12-13 16:47:25	1702457246cxOf.mp3	\N		1	2023-12-13 16:50:02	2023-12-13 16:50:02	35
2737	\N	\N	2	2	2023-12-13 16:53:43	2023-12-13 16:53:45	1702457625IWNn.mp3	\N		1	2023-12-13 17:00:03	2023-12-13 17:00:03	35
2738	\N	\N	2	1	2023-12-13 17:06:11	2023-12-13 17:06:12	17024583739ZKx.mp3	\N		1	2023-12-13 17:10:03	2023-12-13 17:10:03	35
2739	\N	\N	2	3	2023-12-13 17:06:17	2023-12-13 17:06:20	1702458380S2Pe.mp3	\N		1	2023-12-13 17:10:03	2023-12-13 17:10:03	35
2740	\N	\N	2	2	2023-12-13 17:06:24	2023-12-13 17:06:26	1702458386LY3k.mp3	\N		1	2023-12-13 17:10:03	2023-12-13 17:10:03	35
2741	\N	\N	2	1564	2023-12-13 16:44:27	2023-12-13 17:10:31	17024586323aZr.mp3	\N		1	2023-12-13 17:20:02	2023-12-13 17:20:02	35
2742	\N	\N	2	1565	2023-12-13 16:44:28	2023-12-13 17:10:33	1702458634dtEl.mp3	\N		1	2023-12-13 17:20:02	2023-12-13 17:20:02	35
2743	\N	\N	2	2	2023-12-14 14:52:45	2023-12-14 14:52:47	17025367682ulA.mp3	\N		1	2023-12-14 15:00:03	2023-12-14 15:00:03	35
2744	\N	\N	2	1	2023-12-14 14:52:49	2023-12-14 14:52:50	1702536771afVo.mp3	\N		1	2023-12-14 15:00:03	2023-12-14 15:00:03	35
2745	\N	\N	2	2	2023-12-14 14:52:53	2023-12-14 14:52:55	1702536775u1IN.mp3	\N		1	2023-12-14 15:00:03	2023-12-14 15:00:03	35
2746	\N	\N	2	1	2023-12-14 14:52:57	2023-12-14 14:52:58	1702536778hNVJ.mp3	\N		1	2023-12-14 15:00:03	2023-12-14 15:00:03	35
2747	\N	\N	2	1	2023-12-14 14:53:23	2023-12-14 14:53:24	1702536804b6lh.mp3	\N		1	2023-12-14 15:00:03	2023-12-14 15:00:03	35
2748	\N	\N	2	2	2023-12-14 14:53:27	2023-12-14 14:53:29	17025368109yQJ.mp3	\N		1	2023-12-14 15:00:03	2023-12-14 15:00:03	35
2749	\N	\N	2	2	2023-12-14 14:53:49	2023-12-14 14:53:51	1702536832Kbk2.mp3	\N		1	2023-12-14 15:00:03	2023-12-14 15:00:03	35
2750	\N	\N	2	2	2023-12-14 14:53:53	2023-12-14 14:53:55	1702536836jgKK.mp3	\N		1	2023-12-14 15:00:03	2023-12-14 15:00:03	35
2751	\N	\N	2	1	2023-12-14 14:54:05	2023-12-14 14:54:06	1702536847lb22.mp3	\N		1	2023-12-14 15:00:03	2023-12-14 15:00:03	35
2752	\N	\N	2	4	2023-12-14 14:54:35	2023-12-14 14:54:39	1702536879SyWk.mp3	\N		1	2023-12-14 15:00:03	2023-12-14 15:00:03	35
2753	\N	\N	2	3	2023-12-14 14:54:45	2023-12-14 14:54:48	1702536888PFAC.mp3	\N		1	2023-12-14 15:00:03	2023-12-14 15:00:03	35
2754	\N	\N	2	5	2023-12-14 14:56:01	2023-12-14 14:56:06	1702536967RJPb.mp3	\N		1	2023-12-14 15:00:03	2023-12-14 15:00:03	35
2755	\N	\N	2	2	2023-12-14 14:56:10	2023-12-14 14:56:12	17025369720MhM.mp3	\N		1	2023-12-14 15:00:03	2023-12-14 15:00:03	35
2756	\N	\N	2	\N	2023-12-14 14:56:14	2023-12-14 14:56:14	1702536974ZlM1.mp3	\N		1	2023-12-14 15:00:03	2023-12-14 15:00:03	35
2757	\N	\N	2	2	2023-12-14 14:58:34	2023-12-14 14:58:36	1702537116tJGX.mp3	\N		1	2023-12-14 15:00:03	2023-12-14 15:00:03	35
2758	\N	\N	2	2	2023-12-14 14:58:39	2023-12-14 14:58:41	1702537122qUvC.mp3	\N		1	2023-12-14 15:00:03	2023-12-14 15:00:03	35
2759	\N	\N	2	\N	2023-12-14 15:12:43	2023-12-14 15:12:43	1702537964Cab9.mp3	\N		1	2023-12-14 15:20:02	2023-12-14 15:20:02	35
2760	\N	\N	2	2	2023-12-14 15:12:43	2023-12-14 15:12:45	17025379664QjV.mp3	\N		1	2023-12-14 15:20:02	2023-12-14 15:20:02	35
2761	\N	\N	2	\N	2023-12-14 15:12:46	2023-12-14 15:12:46	1702537967h8zR.mp3	\N		1	2023-12-14 15:20:02	2023-12-14 15:20:02	35
2762	\N	\N	2	2	2023-12-14 16:03:35	2023-12-14 16:03:37	1702541017U2WG.mp3	\N		1	2023-12-14 16:10:02	2023-12-14 16:10:02	35
2763	\N	\N	2	1	2023-12-14 16:03:38	2023-12-14 16:03:39	1702541019r4s9.mp3	\N		1	2023-12-14 16:10:02	2023-12-14 16:10:02	35
2764	\N	\N	2	3	2023-12-14 17:33:20	2023-12-14 17:33:23	1702546404o9LU.mp3	\N		1	2023-12-14 17:40:02	2023-12-14 17:40:02	35
2765	\N	\N	2	1	2023-12-14 17:33:37	2023-12-14 17:33:38	17025464195RAy.mp3	\N		1	2023-12-14 17:40:02	2023-12-14 17:40:02	35
2766	\N	\N	2	\N	2023-12-14 17:33:40	2023-12-14 17:33:40	1702546421s0xm.mp3	\N		1	2023-12-14 17:40:02	2023-12-14 17:40:02	35
2767	\N	\N	2	5	2023-12-14 17:33:57	2023-12-14 17:34:02	1702546442csq7.mp3	\N		1	2023-12-14 17:40:02	2023-12-14 17:40:02	35
2768	\N	\N	2	2	2023-12-14 17:34:11	2023-12-14 17:34:13	1702546453xmrU.mp3	\N		1	2023-12-14 17:40:02	2023-12-14 17:40:02	35
2769	\N	\N	2	2	2023-12-14 17:34:16	2023-12-14 17:34:18	1702546458XyU3.mp3	\N		1	2023-12-14 17:40:02	2023-12-14 17:40:02	35
2770	\N	\N	2	2	2023-12-14 17:34:25	2023-12-14 17:34:27	1702546469cVYJ.mp3	\N		1	2023-12-14 17:40:02	2023-12-14 17:40:02	35
2771	\N	\N	2	3	2023-12-14 17:34:35	2023-12-14 17:34:38	17025464797WXK.mp3	\N		1	2023-12-14 17:40:02	2023-12-14 17:40:02	35
2772	\N	\N	2	\N	2023-12-14 17:34:58	2023-12-14 17:34:58	17025464998nPo.mp3	\N		1	2023-12-14 17:40:02	2023-12-14 17:40:02	35
2773	\N	\N	2	2	2023-12-14 17:35:03	2023-12-14 17:35:05	1702546506NiNg.mp3	\N		1	2023-12-14 17:40:02	2023-12-14 17:40:02	35
2774	\N	\N	2	\N	2023-12-15 09:15:36	2023-12-15 09:15:36	1702602937pO3Y.mp3	\N		1	2023-12-15 09:20:02	2023-12-15 09:20:02	35
2775	\N	\N	2	2	2023-12-15 09:22:22	2023-12-15 09:22:24	1702603345dxzk.mp3	\N		1	2023-12-15 09:30:02	2023-12-15 09:30:02	35
2776	\N	\N	2	2	2023-12-15 09:25:09	2023-12-15 09:25:11	1702603511lRIF.mp3	\N		1	2023-12-15 09:30:02	2023-12-15 09:30:02	35
2777	\N	\N	2	2	2023-12-15 09:25:26	2023-12-15 09:25:28	1702603529zVK8.mp3	\N		1	2023-12-15 09:30:02	2023-12-15 09:30:02	35
2778	\N	\N	2	2	2023-12-15 09:29:35	2023-12-15 09:29:37	1702603778Seth.mp3	\N		1	2023-12-15 09:30:02	2023-12-15 09:30:02	35
2779	\N	\N	2	2	2023-12-15 09:29:44	2023-12-15 09:29:46	17026037867Duh.mp3	\N		1	2023-12-15 09:30:02	2023-12-15 09:30:02	35
2780	\N	\N	2	1	2023-12-15 09:38:46	2023-12-15 09:38:47	1702604328gvrh.mp3	\N		1	2023-12-15 09:40:02	2023-12-15 09:40:02	35
2781	\N	\N	2	2	2023-12-15 09:38:53	2023-12-15 09:38:55	1702604336zcfL.mp3	\N		1	2023-12-15 09:40:02	2023-12-15 09:40:02	35
2782	\N	\N	2	2	2023-12-15 09:39:01	2023-12-15 09:39:03	1702604344Oc5b.mp3	\N		1	2023-12-15 09:40:02	2023-12-15 09:40:02	35
2783	\N	\N	2	1	2023-12-15 09:39:04	2023-12-15 09:39:05	1702604345RP7J.mp3	\N		1	2023-12-15 09:40:02	2023-12-15 09:40:02	35
2784	\N	\N	2	3	2023-12-15 09:39:11	2023-12-15 09:39:14	1702604354Bj0f.mp3	\N		1	2023-12-15 09:40:02	2023-12-15 09:40:02	35
2785	\N	\N	2	1538	2023-12-15 09:18:57	2023-12-15 09:44:35	1702604676izve.mp3	\N		1	2023-12-15 09:50:02	2023-12-15 09:50:02	35
2786	\N	\N	2	1	2023-12-15 10:24:45	2023-12-15 10:24:46	1702607087LcvQ.mp3	\N		1	2023-12-15 10:30:03	2023-12-15 10:30:03	35
2787	\N	\N	2	2	2023-12-15 10:24:50	2023-12-15 10:24:52	17026070939WIh.mp3	\N		1	2023-12-15 10:30:03	2023-12-15 10:30:03	35
2788	\N	\N	2	3	2023-12-15 10:24:55	2023-12-15 10:24:58	1702607098Auax.mp3	\N		1	2023-12-15 10:30:03	2023-12-15 10:30:03	35
2789	\N	\N	2	3	2023-12-15 10:24:59	2023-12-15 10:25:02	1702607103QETL.mp3	\N		1	2023-12-15 10:30:03	2023-12-15 10:30:03	35
2790	\N	\N	2	1	2023-12-15 10:25:33	2023-12-15 10:25:34	1702607135ZnUz.mp3	\N		1	2023-12-15 10:30:03	2023-12-15 10:30:03	35
2791	\N	\N	2	2	2023-12-15 10:25:38	2023-12-15 10:25:40	1702607141DXFD.mp3	\N		1	2023-12-15 10:30:03	2023-12-15 10:30:03	35
2792	\N	\N	2	\N	2023-12-15 10:25:51	2023-12-15 10:25:51	1702607152W18P.mp3	\N		1	2023-12-15 10:30:03	2023-12-15 10:30:03	35
2793	\N	\N	2	\N	2023-12-15 10:26:00	2023-12-15 10:26:00	1702607160zPdl.mp3	\N		1	2023-12-15 10:30:03	2023-12-15 10:30:03	35
2794	\N	\N	2	2	2023-12-15 10:26:01	2023-12-15 10:26:03	1702607163lHZg.mp3	\N		1	2023-12-15 10:30:03	2023-12-15 10:30:03	35
2795	\N	\N	2	1	2023-12-15 10:26:21	2023-12-15 10:26:22	1702607184yMhX.mp3	\N		1	2023-12-15 10:30:03	2023-12-15 10:30:03	35
2796	\N	\N	2	4	2023-12-15 10:43:59	2023-12-15 10:44:03	1702608251n7qd.mp3	\N		1	2023-12-15 10:50:02	2023-12-15 10:50:02	35
2797	\N	\N	2	4	2023-12-15 10:44:13	2023-12-15 10:44:17	1702608259ROPv.mp3	\N		1	2023-12-15 10:50:02	2023-12-15 10:50:02	35
2798	\N	\N	2	1	2023-12-15 10:44:21	2023-12-15 10:44:22	1702608263UAiO.mp3	\N		1	2023-12-15 10:50:02	2023-12-15 10:50:02	35
2799	\N	\N	2	1	2023-12-15 10:44:25	2023-12-15 10:44:26	1702608268Owu6.mp3	\N		1	2023-12-15 10:50:02	2023-12-15 10:50:02	35
2800	\N	\N	2	2	2023-12-15 10:44:29	2023-12-15 10:44:31	1702608272Y5lB.mp3	\N		1	2023-12-15 10:50:02	2023-12-15 10:50:02	35
2801	\N	\N	2	1	2023-12-15 10:44:33	2023-12-15 10:44:34	1702608276JbeN.mp3	\N		1	2023-12-15 10:50:02	2023-12-15 10:50:02	35
2802	\N	\N	2	1	2023-12-15 10:44:41	2023-12-15 10:44:42	1702608285rhCi.mp3	\N		1	2023-12-15 10:50:02	2023-12-15 10:50:02	35
2803	\N	\N	2	5	2023-12-15 10:44:53	2023-12-15 10:44:58	1702608300lQI3.mp3	\N		1	2023-12-15 10:50:02	2023-12-15 10:50:02	35
2804	\N	\N	2	3	2023-12-15 10:45:00	2023-12-15 10:45:03	1702608304EuRw.mp3	\N		1	2023-12-15 10:50:02	2023-12-15 10:50:02	35
2805	\N	\N	2	2	2023-12-15 13:10:49	2023-12-15 13:10:51	1702617052hcBg.mp3	\N		1	2023-12-15 13:20:02	2023-12-15 13:20:02	35
2806	\N	\N	2	1	2023-12-15 13:10:53	2023-12-15 13:10:54	17026170557vMr.mp3	\N		1	2023-12-15 13:20:02	2023-12-15 13:20:02	35
2807	\N	\N	2	1	2023-12-15 13:11:11	2023-12-15 13:11:12	1702617073c7vO.mp3	\N		1	2023-12-15 13:20:02	2023-12-15 13:20:02	35
2808	\N	\N	2	1	2023-12-15 13:19:41	2023-12-15 13:19:42	1702617582eDf0.mp3	\N		1	2023-12-15 13:20:02	2023-12-15 13:20:02	35
2809	\N	\N	2	2	2023-12-15 13:32:00	2023-12-15 13:32:02	1702618323DQXv.mp3	\N		1	2023-12-15 13:40:03	2023-12-15 13:40:03	35
2810	\N	\N	2	\N	2023-12-15 13:32:11	2023-12-15 13:32:11	1702618332zgpU.mp3	\N		1	2023-12-15 13:40:03	2023-12-15 13:40:03	35
2811	\N	\N	2	2	2023-12-15 13:32:17	2023-12-15 13:32:19	17026183392FGL.mp3	\N		1	2023-12-15 13:40:03	2023-12-15 13:40:03	35
2812	\N	\N	2	1	2023-12-15 13:32:30	2023-12-15 13:32:31	17026183518nE3.mp3	\N		1	2023-12-15 13:40:03	2023-12-15 13:40:03	35
2813	\N	\N	2	2	2023-12-15 13:32:48	2023-12-15 13:32:50	1702618370tlV9.mp3	\N		1	2023-12-15 13:40:03	2023-12-15 13:40:03	35
2814	\N	\N	2	\N	2023-12-15 13:32:55	2023-12-15 13:32:55	1702618376UQgp.mp3	\N		1	2023-12-15 13:40:03	2023-12-15 13:40:03	35
2815	\N	\N	2	1	2023-12-15 13:33:01	2023-12-15 13:33:02	17026183834XBJ.mp3	\N		1	2023-12-15 13:40:03	2023-12-15 13:40:03	35
2816	\N	\N	2	1	2023-12-15 13:35:19	2023-12-15 13:35:20	1702618521b9gB.mp3	\N		1	2023-12-15 13:40:03	2023-12-15 13:40:03	35
2817	\N	\N	2	2	2023-12-15 13:35:21	2023-12-15 13:35:23	1702618523uEzj.mp3	\N		1	2023-12-15 13:40:03	2023-12-15 13:40:03	35
2818	\N	\N	2	2	2023-12-15 13:35:23	2023-12-15 13:35:25	1702618525S66M.mp3	\N		1	2023-12-15 13:40:03	2023-12-15 13:40:03	35
2819	\N	\N	2	2	2023-12-15 13:35:33	2023-12-15 13:35:35	17026185362jlC.mp3	\N		1	2023-12-15 13:40:03	2023-12-15 13:40:03	35
2820	\N	\N	2	1	2023-12-15 13:35:54	2023-12-15 13:35:55	17026185565OXq.mp3	\N		1	2023-12-15 13:40:03	2023-12-15 13:40:03	35
2821	\N	\N	2	1	2023-12-15 13:36:16	2023-12-15 13:36:17	1702618578OgNS.mp3	\N		1	2023-12-15 13:40:03	2023-12-15 13:40:03	35
2822	\N	\N	2	\N	2023-12-15 14:10:22	2023-12-15 14:10:22	1702620623e3dm.mp3	\N		1	2023-12-15 14:20:02	2023-12-15 14:20:02	35
2823	\N	\N	2	1	2023-12-15 14:10:41	2023-12-15 14:10:42	17026206438Jao.mp3	\N		1	2023-12-15 14:20:02	2023-12-15 14:20:02	35
2824	\N	\N	2	1	2023-12-15 14:13:35	2023-12-15 14:13:36	1702620817y9q6.mp3	\N		1	2023-12-15 14:20:02	2023-12-15 14:20:02	35
2825	\N	\N	2	1	2023-12-15 14:13:52	2023-12-15 14:13:53	1702620834VfDv.mp3	\N		1	2023-12-15 14:20:02	2023-12-15 14:20:02	35
2826	\N	\N	2	2	2023-12-15 14:13:58	2023-12-15 14:14:00	1702620841lljZ.mp3	\N		1	2023-12-15 14:20:02	2023-12-15 14:20:02	35
2827	\N	\N	2	1	2023-12-15 14:14:22	2023-12-15 14:14:23	1702620864L6th.mp3	\N		1	2023-12-15 14:20:02	2023-12-15 14:20:02	35
2828	\N	\N	2	2	2023-12-15 14:14:28	2023-12-15 14:14:30	170262087183ck.mp3	\N		1	2023-12-15 14:20:02	2023-12-15 14:20:02	35
2829	\N	\N	2	1	2023-12-15 14:14:51	2023-12-15 14:14:52	1702620893DM6A.mp3	\N		1	2023-12-15 14:20:02	2023-12-15 14:20:02	35
2830	\N	\N	2	\N	2023-12-15 14:15:41	2023-12-15 14:15:41	1702620941u1YH.mp3	\N		1	2023-12-15 14:20:02	2023-12-15 14:20:02	35
2831	\N	\N	2	4	2023-12-15 14:15:47	2023-12-15 14:15:51	1702620952jsVO.mp3	\N		1	2023-12-15 14:20:02	2023-12-15 14:20:02	35
2832	\N	\N	2	1	2023-12-15 14:17:59	2023-12-15 14:18:00	1702621081RJoo.mp3	\N		1	2023-12-15 14:20:02	2023-12-15 14:20:02	35
2833	\N	\N	2	\N	2023-12-15 14:18:02	2023-12-15 14:18:02	1702621083f5U8.mp3	\N		1	2023-12-15 14:20:02	2023-12-15 14:20:02	35
2834	\N	\N	2	2	2023-12-15 14:18:04	2023-12-15 14:18:06	1702621086Lbdu.mp3	\N		1	2023-12-15 14:20:02	2023-12-15 14:20:02	35
2835	\N	\N	2	1	2023-12-15 14:18:23	2023-12-15 14:18:24	17026211049w4g.mp3	\N		1	2023-12-15 14:20:02	2023-12-15 14:20:02	35
2836	\N	\N	2	1	2023-12-15 14:18:25	2023-12-15 14:18:26	1702621107BnrZ.mp3	\N		1	2023-12-15 14:20:02	2023-12-15 14:20:02	35
2837	\N	\N	2	2	2023-12-15 14:19:08	2023-12-15 14:19:10	1702621151SXwU.mp3	\N		1	2023-12-15 14:20:02	2023-12-15 14:20:02	35
2838	\N	\N	2	1	2023-12-15 14:19:15	2023-12-15 14:19:16	1702621157qhPZ.mp3	\N		1	2023-12-15 14:20:02	2023-12-15 14:20:02	35
2839	\N	\N	2	1	2023-12-15 14:19:22	2023-12-15 14:19:23	1702621163u10H.mp3	\N		1	2023-12-15 14:20:02	2023-12-15 14:20:02	35
2840	\N	\N	2	1	2023-12-15 14:19:25	2023-12-15 14:19:26	1702621167NJoI.mp3	\N		1	2023-12-15 14:20:02	2023-12-15 14:20:02	35
2841	\N	\N	2	2	2023-12-15 14:19:33	2023-12-15 14:19:35	1702621175yB5O.mp3	\N		1	2023-12-15 14:20:02	2023-12-15 14:20:02	35
2842	\N	\N	2	2	2023-12-15 14:19:38	2023-12-15 14:19:40	1702621181iTgh.mp3	\N		1	2023-12-15 14:20:02	2023-12-15 14:20:02	35
2843	\N	\N	2	2	2023-12-15 14:19:49	2023-12-15 14:19:51	1702621192HKVl.mp3	\N		1	2023-12-15 14:20:02	2023-12-15 14:20:02	35
2844	\N	\N	2	1	2023-12-15 14:19:55	2023-12-15 14:19:56	1702621196SrgX.mp3	\N		1	2023-12-15 14:20:02	2023-12-15 14:20:02	35
2845	\N	\N	2	1	2023-12-15 14:20:03	2023-12-15 14:20:04	1702621205fbYe.mp3	\N		1	2023-12-15 14:30:03	2023-12-15 14:30:03	35
2846	\N	\N	2	\N	2023-12-15 14:20:13	2023-12-15 14:20:13	1702621213iWAf.mp3	\N		1	2023-12-15 14:30:03	2023-12-15 14:30:03	35
2847	\N	\N	2	1221	2023-12-15 14:20:02	2023-12-15 14:40:23	1702622424ckL6.mp3	\N		1	2023-12-15 14:50:02	2023-12-15 14:50:02	35
2848	\N	\N	2	\N	2023-12-15 14:42:15	2023-12-15 14:42:15	1702622535QisW.mp3	\N		1	2023-12-15 14:50:02	2023-12-15 14:50:02	35
2849	\N	\N	2	\N	2023-12-15 14:42:15	2023-12-15 14:42:15	1702622537Aa0w.mp3	\N		1	2023-12-15 14:50:02	2023-12-15 14:50:02	35
2850	\N	\N	2	2	2023-12-15 15:17:10	2023-12-15 15:17:12	1702624632TNeX.mp3	\N		1	2023-12-15 15:20:02	2023-12-15 15:20:02	35
2851	\N	\N	2	2	2023-12-15 15:19:32	2023-12-15 15:19:34	1702624775jq9A.mp3	\N		1	2023-12-15 15:20:02	2023-12-15 15:20:02	35
2852	\N	\N	2	3	2023-12-15 15:19:37	2023-12-15 15:19:40	1702624781d4id.mp3	\N		1	2023-12-15 15:20:02	2023-12-15 15:20:02	35
2853	\N	\N	2	\N	2023-12-15 15:50:21	2023-12-15 15:50:21	17026266214kIK.mp3	\N		1	2023-12-15 16:00:03	2023-12-15 16:00:03	35
2854	\N	\N	2	2	2023-12-15 15:50:27	2023-12-15 15:50:29	1702626629ZCsD.mp3	\N		1	2023-12-15 16:00:03	2023-12-15 16:00:03	35
2855	\N	\N	2	1	2023-12-15 15:50:46	2023-12-15 15:50:47	1702626648BFd3.mp3	\N		1	2023-12-15 16:00:03	2023-12-15 16:00:03	35
2856	\N	\N	2	3	2023-12-15 15:50:51	2023-12-15 15:50:54	1702626655LBNE.mp3	\N		1	2023-12-15 16:00:03	2023-12-15 16:00:03	35
2857	\N	\N	2	2	2023-12-15 15:50:58	2023-12-15 15:51:00	1702626660YT3v.mp3	\N		1	2023-12-15 16:00:03	2023-12-15 16:00:03	35
2858	\N	\N	2	2	2023-12-15 15:51:11	2023-12-15 15:51:13	17026266741X8c.mp3	\N		1	2023-12-15 16:00:03	2023-12-15 16:00:03	35
2859	\N	\N	2	2	2023-12-15 15:51:16	2023-12-15 15:51:18	1702626679A6JE.mp3	\N		1	2023-12-15 16:00:03	2023-12-15 16:00:03	35
2860	\N	\N	2	2	2023-12-15 15:51:20	2023-12-15 15:51:22	1702626683eIUs.mp3	\N		1	2023-12-15 16:00:03	2023-12-15 16:00:03	35
2861	\N	\N	2	\N	2023-12-15 15:51:28	2023-12-15 15:51:28	17026266894WNo.mp3	\N		1	2023-12-15 16:00:03	2023-12-15 16:00:03	35
2862	\N	\N	2	3	2023-12-15 15:52:01	2023-12-15 15:52:04	1702626724JUe4.mp3	\N		1	2023-12-15 16:00:03	2023-12-15 16:00:03	35
2863	\N	\N	2	\N	2023-12-15 16:33:12	2023-12-15 16:33:12	17026291931FYg.mp3	\N		1	2023-12-15 16:40:03	2023-12-15 16:40:03	35
2864	\N	\N	2	1	2023-12-15 16:36:55	2023-12-15 16:36:56	1702629417vsoa.mp3	\N		1	2023-12-15 16:40:03	2023-12-15 16:40:03	35
2865	\N	\N	2	1	2023-12-15 16:46:28	2023-12-15 16:46:29	1702629990vCok.mp3	\N		1	2023-12-15 16:50:02	2023-12-15 16:50:02	35
2866	\N	\N	2	4	2023-12-15 16:49:03	2023-12-15 16:49:07	1702630148bDfC.mp3	\N		1	2023-12-15 16:50:02	2023-12-15 16:50:02	35
2867	\N	\N	2	2	2023-12-15 16:49:16	2023-12-15 16:49:18	1702630158Hr0I.mp3	\N		1	2023-12-15 16:50:02	2023-12-15 16:50:02	35
2868	\N	\N	2	\N	2023-12-15 16:49:36	2023-12-15 16:49:36	1702630176N5Si.mp3	\N		1	2023-12-15 16:50:02	2023-12-15 16:50:02	35
2869	\N	\N	2	1	2023-12-15 17:16:59	2023-12-15 17:17:00	1702631821qLvy.mp3	\N		1	2023-12-15 17:20:03	2023-12-15 17:20:03	35
2870	\N	\N	2	1	2023-12-15 17:17:07	2023-12-15 17:17:08	1702631828VNWv.mp3	\N		1	2023-12-15 17:20:03	2023-12-15 17:20:03	35
2871	\N	\N	2	\N	2023-12-15 17:19:12	2023-12-15 17:19:12	1702631952NT6N.mp3	\N		1	2023-12-15 17:20:03	2023-12-15 17:20:03	35
2872	\N	\N	2	\N	2023-12-15 17:19:21	2023-12-15 17:19:21	1702631962H1X7.mp3	\N		1	2023-12-15 17:20:03	2023-12-15 17:20:03	35
2873	\N	\N	2	1	2023-12-15 17:34:19	2023-12-15 17:34:20	17026328610al3.mp3	\N		1	2023-12-15 17:40:03	2023-12-15 17:40:03	35
2874	\N	\N	2	\N	2023-12-15 17:44:31	2023-12-15 17:44:31	1702633472yvt0.mp3	\N		1	2023-12-15 17:50:02	2023-12-15 17:50:02	35
2875	\N	\N	2	3	2023-12-15 18:04:03	2023-12-15 18:04:06	1702634647tocI.mp3	\N		1	2023-12-15 18:10:03	2023-12-15 18:10:03	35
2876	\N	\N	2	\N	2023-12-15 18:05:34	2023-12-15 18:05:34	17026347355exE.mp3	\N		1	2023-12-15 18:10:03	2023-12-15 18:10:03	35
2877	\N	\N	2	\N	2023-12-15 18:05:35	2023-12-15 18:05:35	1702634736Wnrl.mp3	\N		1	2023-12-15 18:10:03	2023-12-15 18:10:03	35
2878	\N	\N	2	1	2023-12-15 20:09:49	2023-12-15 20:09:50	1702642191ohLR.mp3	\N		1	2023-12-15 20:10:02	2023-12-15 20:10:02	35
2879	\N	\N	2	1	2023-12-15 20:10:02	2023-12-15 20:10:03	1702642203yRoK.mp3	\N		1	2023-12-15 20:20:02	2023-12-15 20:20:02	35
2880	\N	\N	2	2	2023-12-16 17:59:31	2023-12-16 17:59:33	17027207742Yqa.mp3	\N		1	2023-12-16 18:00:02	2023-12-16 18:00:02	35
2881	\N	\N	2	4	2023-12-16 17:59:42	2023-12-16 17:59:46	1702720786x64m.mp3	\N		1	2023-12-16 18:00:02	2023-12-16 18:00:02	35
2882	\N	\N	2	2	2023-12-16 17:59:49	2023-12-16 17:59:51	1702720792k3IR.mp3	\N		1	2023-12-16 18:00:02	2023-12-16 18:00:02	35
2883	\N	\N	2	1	2023-12-16 18:02:06	2023-12-16 18:02:07	1702720928jXNj.mp3	\N		1	2023-12-16 18:10:03	2023-12-16 18:10:03	35
2884	\N	\N	2	2	2023-12-16 18:57:00	2023-12-16 18:57:02	1702724223LDdp.mp3	\N		1	2023-12-16 19:00:02	2023-12-16 19:00:02	35
2885	\N	\N	2	2	2023-12-16 18:57:03	2023-12-16 18:57:05	1702724225KPHr.mp3	\N		1	2023-12-16 19:00:02	2023-12-16 19:00:02	35
2886	\N	\N	2	1	2023-12-16 19:26:15	2023-12-16 19:26:16	1702725976gRFw.mp3	\N		1	2023-12-16 19:30:02	2023-12-16 19:30:02	35
2887	\N	\N	2	1	2023-12-16 19:26:25	2023-12-16 19:26:26	1702725987q21I.mp3	\N		1	2023-12-16 19:30:02	2023-12-16 19:30:02	35
2888	\N	\N	2	\N	2023-12-16 19:26:53	2023-12-16 19:26:53	1702726014fceo.mp3	\N		1	2023-12-16 19:30:02	2023-12-16 19:30:02	35
2889	\N	\N	2	1	2023-12-16 19:26:58	2023-12-16 19:26:59	1702726020Vmcy.mp3	\N		1	2023-12-16 19:30:02	2023-12-16 19:30:02	35
2890	\N	\N	2	2	2023-12-16 19:27:58	2023-12-16 19:28:00	1702726080v2Gq.mp3	\N		1	2023-12-16 19:30:02	2023-12-16 19:30:02	35
2891	\N	\N	2	\N	2023-12-16 19:29:36	2023-12-16 19:29:36	1702726176SIOB.mp3	\N		1	2023-12-16 19:30:02	2023-12-16 19:30:02	35
2893	\N	\N	2	1	2023-12-16 19:32:59	2023-12-16 19:33:00	1702726381LV13.mp3	\N		1	2023-12-16 19:40:03	2023-12-16 19:40:03	35
2894	\N	\N	2	1	2023-12-16 19:33:02	2023-12-16 19:33:03	1702726384vxQD.mp3	\N		1	2023-12-16 19:40:03	2023-12-16 19:40:03	35
2895	\N	\N	2	2	2023-12-16 19:33:04	2023-12-16 19:33:06	1702726386VLks.mp3	\N		1	2023-12-16 19:40:03	2023-12-16 19:40:03	35
2896	\N	\N	2	1	2023-12-18 10:46:18	2023-12-18 10:46:19	1702867580l10g.mp3	\N		1	2023-12-18 10:50:02	2023-12-18 10:50:02	35
2897	\N	\N	2	1	2023-12-18 11:07:50	2023-12-18 11:07:51	1702868872AhMO.mp3	\N		1	2023-12-18 11:10:02	2023-12-18 11:10:02	35
2898	\N	\N	2	3	2023-12-18 11:16:50	2023-12-18 11:16:53	1702869414wXuL.mp3	\N		1	2023-12-18 11:20:03	2023-12-18 11:20:03	35
2899	\N	\N	2	\N	2023-12-18 11:41:37	2023-12-18 11:41:37	1702870898DJx6.mp3	\N		1	2023-12-18 11:50:03	2023-12-18 11:50:03	35
2900	\N	\N	2	\N	2023-12-18 11:41:40	2023-12-18 11:41:40	1702870901XPss.mp3	\N		1	2023-12-18 11:50:03	2023-12-18 11:50:03	35
2901	\N	\N	2	3	2023-12-18 11:41:40	2023-12-18 11:41:43	1702870903I2gh.mp3	\N		1	2023-12-18 11:50:03	2023-12-18 11:50:03	35
2902	\N	\N	2	2	2023-12-18 11:41:43	2023-12-18 11:41:45	1702870906qaFN.mp3	\N		1	2023-12-18 11:50:03	2023-12-18 11:50:03	35
2903	\N	\N	2	2	2023-12-18 11:41:48	2023-12-18 11:41:50	1702870911k0gh.mp3	\N		1	2023-12-18 11:50:03	2023-12-18 11:50:03	35
2904	\N	\N	2	1	2023-12-18 11:48:14	2023-12-18 11:48:15	1702871296AhN5.mp3	\N		1	2023-12-18 11:50:03	2023-12-18 11:50:03	35
2905	\N	\N	2	1	2023-12-18 11:49:08	2023-12-18 11:49:09	1702871350RPUF.mp3	\N		1	2023-12-18 11:50:03	2023-12-18 11:50:03	35
2906	\N	\N	2	2	2023-12-18 14:45:50	2023-12-18 14:45:52	1702881953D4Ai.mp3	\N		1	2023-12-18 14:50:02	2023-12-18 14:50:02	35
2907	\N	\N	2	3	2023-12-18 14:46:01	2023-12-18 14:46:04	1702881964lvGw.mp3	\N		1	2023-12-18 14:50:02	2023-12-18 14:50:02	35
2908	\N	\N	2	2	2023-12-18 14:46:06	2023-12-18 14:46:08	1702881969ugj6.mp3	\N		1	2023-12-18 14:50:02	2023-12-18 14:50:02	35
2909	\N	\N	2	\N	2023-12-18 14:46:34	2023-12-18 14:46:34	17028819948l1C.mp3	\N		1	2023-12-18 14:50:02	2023-12-18 14:50:02	35
2910	\N	\N	2	3	2023-12-21 16:59:20	2023-12-21 16:59:23	1703149163hkrN.mp3	\N		1	2023-12-21 17:00:02	2023-12-21 17:00:02	35
2911	\N	\N	2	4	2023-12-21 16:59:24	2023-12-21 16:59:28	1703149169THp7.mp3	\N		1	2023-12-21 17:00:02	2023-12-21 17:00:02	35
2912	\N	\N	2	\N	2023-12-21 16:59:31	2023-12-21 16:59:31	1703149171zllw.mp3	\N		1	2023-12-21 17:00:02	2023-12-21 17:00:02	35
2913	\N	\N	2	1	2023-12-21 16:59:31	2023-12-21 16:59:32	1703149172BV5v.mp3	\N		1	2023-12-21 17:00:02	2023-12-21 17:00:02	35
2914	\N	\N	2	1	2023-12-21 16:59:36	2023-12-21 16:59:37	1703149178DAZ7.mp3	\N		1	2023-12-21 17:00:02	2023-12-21 17:00:02	35
2915	\N	\N	2	3	2023-12-21 16:59:41	2023-12-21 16:59:44	1703149185EDXB.mp3	\N		1	2023-12-21 17:00:02	2023-12-21 17:00:02	35
2916	\N	\N	2	\N	2024-01-31 14:52:07	2024-01-31 14:52:07	1706683932tX2m.mp3	\N		1	2024-01-31 15:00:03	2024-01-31 15:00:03	35
2917	\N	\N	2	2	2024-01-31 14:52:07	2024-01-31 14:52:09	17066839328a7z.mp3	\N		1	2024-01-31 15:00:03	2024-01-31 15:00:03	35
2918	\N	\N	2	1	2024-01-31 14:52:09	2024-01-31 14:52:10	1706683932lIi8.mp3	\N		1	2024-01-31 15:00:03	2024-01-31 15:00:03	35
2919	\N	\N	2	\N	2024-01-31 14:52:38	2024-01-31 14:52:38	1706683960M0gY.mp3	\N		1	2024-01-31 15:00:03	2024-01-31 15:00:03	35
2920	\N	\N	2	\N	2024-01-31 14:52:43	2024-01-31 14:52:43	1706683965Wwpg.mp3	\N		1	2024-01-31 15:00:03	2024-01-31 15:00:03	35
2921	\N	\N	2	\N	2024-01-31 14:52:44	2024-01-31 14:52:44	1706683966GKbD.mp3	\N		1	2024-01-31 15:00:03	2024-01-31 15:00:03	35
2922	\N	\N	2	\N	2024-01-31 14:52:45	2024-01-31 14:52:45	1706683966qLfs.mp3	\N		1	2024-01-31 15:00:03	2024-01-31 15:00:03	35
2923	\N	\N	2	1	2024-01-31 14:52:46	2024-01-31 14:52:47	17066839676cI2.mp3	\N		1	2024-01-31 15:00:03	2024-01-31 15:00:03	35
2924	\N	\N	2	\N	2024-01-31 14:52:48	2024-01-31 14:52:48	1706683968t9en.mp3	\N		1	2024-01-31 15:00:03	2024-01-31 15:00:03	35
2925	\N	\N	2	1	2024-01-31 14:52:49	2024-01-31 14:52:50	1706683971FCZc.mp3	\N		1	2024-01-31 15:00:03	2024-01-31 15:00:03	35
2926	\N	\N	2	\N	2024-01-31 14:52:51	2024-01-31 14:52:51	1706683972wjqF.mp3	\N		1	2024-01-31 15:00:03	2024-01-31 15:00:03	35
2927	\N	\N	2	1	2024-01-31 15:53:00	2024-01-31 15:53:01	1706687582cWbR.mp3	\N		1	2024-01-31 16:00:03	2024-01-31 16:00:03	35
2928	\N	\N	2	\N	2024-04-15 18:12:48	2024-04-15 18:12:48	1713175969KHFZ.mp3	\N		1	2024-04-15 18:20:02	2024-04-15 18:20:02	35
2929	\N	\N	2	\N	2024-04-15 18:38:38	2024-04-15 18:38:38	1713177519WiYI.mp3	\N		1	2024-04-15 18:40:02	2024-04-15 18:40:02	35
2930	\N	\N	2	\N	2024-04-15 18:38:40	2024-04-15 18:38:40	17131775214Xoj.mp3	\N		1	2024-04-15 18:40:02	2024-04-15 18:40:02	35
2931	\N	\N	2	\N	2024-04-15 18:39:14	2024-04-15 18:39:14	17131775558dpg.mp3	\N		1	2024-04-15 18:40:02	2024-04-15 18:40:02	35
2932	\N	\N	2	2	2024-04-15 18:39:57	2024-04-15 18:39:59	1713177600JjfM.mp3	\N		1	2024-04-15 18:40:02	2024-04-15 18:40:02	35
2933	\N	\N	2	1	2024-04-15 18:40:01	2024-04-15 18:40:02	1713177603lgC6.mp3	\N		1	2024-04-15 18:50:03	2024-04-15 18:50:03	35
2934	\N	\N	2	3	2024-04-15 18:40:00	2024-04-15 18:40:03	1713177603qOkp.mp3	\N		1	2024-04-15 18:50:03	2024-04-15 18:50:03	35
2935	\N	\N	2	2	2024-04-15 18:40:04	2024-04-15 18:40:06	1713177607bAn8.mp3	\N		1	2024-04-15 18:50:03	2024-04-15 18:50:03	35
2936	\N	\N	2	2	2024-04-15 18:40:26	2024-04-15 18:40:28	1713177629HLAd.mp3	\N		1	2024-04-15 18:50:03	2024-04-15 18:50:03	35
2937	\N	\N	2	\N	2024-04-15 18:40:29	2024-04-15 18:40:29	17131776303Sm5.mp3	\N		1	2024-04-15 18:50:03	2024-04-15 18:50:03	35
2938	\N	\N	2	\N	2024-04-15 19:15:48	2024-04-15 19:15:48	17131797498400.mp3	\N		1	2024-04-15 19:20:02	2024-04-15 19:20:02	35
2939	\N	\N	2	\N	2024-04-15 19:15:48	2024-04-15 19:15:48	1713179749kfuz.mp3	\N		1	2024-04-15 19:20:02	2024-04-15 19:20:02	35
2940	\N	\N	2	\N	2024-04-15 19:15:58	2024-04-15 19:15:58	1713179758kPqX.mp3	\N		1	2024-04-15 19:20:02	2024-04-15 19:20:02	35
2941	\N	\N	2	2	2024-04-15 19:16:04	2024-04-15 19:16:06	1713179766qS1x.mp3	\N		1	2024-04-15 19:20:02	2024-04-15 19:20:02	35
2942	\N	\N	2	\N	2024-04-15 19:16:22	2024-04-15 19:16:22	1713179782ACIK.mp3	\N		1	2024-04-15 19:20:02	2024-04-15 19:20:02	35
2943	\N	\N	2	1	2024-04-16 11:42:41	2024-04-16 11:42:42	1713238963sIhJ.mp3	\N		1	2024-04-16 11:50:02	2024-04-16 11:50:02	35
2944	\N	\N	2	2	2024-04-16 11:42:50	2024-04-16 11:42:52	1713238973Qucj.mp3	\N		1	2024-04-16 11:50:02	2024-04-16 11:50:02	35
2945	\N	\N	2	2	2024-04-16 11:43:55	2024-04-16 11:43:57	17132390388ktr.mp3	\N		1	2024-04-16 11:50:02	2024-04-16 11:50:02	35
2946	\N	\N	2	2	2024-04-16 11:45:29	2024-04-16 11:45:31	1713239131YNis.mp3	\N		1	2024-04-16 11:50:02	2024-04-16 11:50:02	35
2947	\N	\N	2	2	2024-04-16 11:45:39	2024-04-16 11:45:41	1713239142501y.mp3	\N		1	2024-04-16 11:50:02	2024-04-16 11:50:02	35
2948	\N	\N	2	\N	2024-04-16 11:48:10	2024-04-16 11:48:10	1713239291vTQV.mp3	\N		1	2024-04-16 11:50:02	2024-04-16 11:50:02	35
2949	\N	\N	2	\N	2024-04-18 18:02:33	2024-04-18 18:02:33	1713434553Cp6O.mp3	\N		1	2024-04-18 18:10:03	2024-04-18 18:10:03	35
2950	\N	\N	2	\N	2024-04-19 09:05:38	2024-04-19 09:05:38	1713488738tTVB.mp3	\N		1	2024-04-19 09:10:03	2024-04-19 09:10:03	35
2951	\N	\N	2	1	2024-04-19 11:13:25	2024-04-19 11:13:26	1713496407hdAT.mp3	\N		1	2024-04-19 11:20:02	2024-04-19 11:20:02	35
2952	\N	\N	2	1	2024-04-22 14:10:42	2024-04-22 14:10:43	1713766243sMWm.mp3	\N		1	2024-04-22 14:20:02	2024-04-22 14:20:02	35
2953	\N	\N	2	\N	2024-04-22 14:11:13	2024-04-22 14:11:13	1713766274z1zc.mp3	\N		1	2024-04-22 14:20:02	2024-04-22 14:20:02	35
2954	\N	\N	2	\N	2024-04-22 14:11:39	2024-04-22 14:11:39	1713766300Fbj8.mp3	\N		1	2024-04-22 14:20:02	2024-04-22 14:20:02	35
2955	\N	\N	2	11	2024-04-22 14:12:11	2024-04-22 14:12:22	17137663441R8C.mp3	\N		1	2024-04-22 14:20:02	2024-04-22 14:20:02	35
2956	\N	\N	2	3	2024-04-22 14:12:36	2024-04-22 14:12:39	1713766359QaVz.mp3	\N		1	2024-04-22 14:20:02	2024-04-22 14:20:02	35
2957	\N	\N	2	3	2024-04-22 14:12:42	2024-04-22 14:12:45	1713766365zSeZ.mp3	\N		1	2024-04-22 14:20:02	2024-04-22 14:20:02	35
2958	\N	\N	2	9	2024-04-22 14:13:18	2024-04-22 14:13:27	1713766408d3n3.mp3	\N		1	2024-04-22 14:20:02	2024-04-22 14:20:02	35
2959	\N	\N	2	3	2024-04-26 17:20:58	2024-04-26 17:21:01	1714123262qBLu.mp3	\N		1	2024-04-26 17:30:02	2024-04-26 17:30:02	35
2960	\N	\N	2	3	2024-04-26 17:21:02	2024-04-26 17:21:05	17141232671hek.mp3	\N		1	2024-04-26 17:30:02	2024-04-26 17:30:02	35
2961	\N	\N	2	2	2024-04-26 17:21:13	2024-04-26 17:21:15	1714123275ywWo.mp3	\N		1	2024-04-26 17:30:02	2024-04-26 17:30:02	35
2962	\N	\N	2	1	2024-05-07 14:27:55	2024-05-07 14:27:56	1715063282fWVY.mp3	\N		1	2024-05-07 14:30:03	2024-05-07 14:30:03	35
2963	\N	\N	2	\N	2024-05-07 15:37:11	2024-05-07 15:37:11	1715067432Mcql.mp3	\N		1	2024-05-07 15:40:02	2024-05-07 15:40:02	35
2964	\N	\N	2	\N	2024-05-07 15:37:31	2024-05-07 15:37:31	1715067452yjEN.mp3	\N		1	2024-05-07 15:40:02	2024-05-07 15:40:02	35
2965	\N	\N	2	\N	2024-05-07 15:38:17	2024-05-07 15:38:17	1715067498oimD.mp3	\N		1	2024-05-07 15:40:02	2024-05-07 15:40:02	35
2966	\N	\N	2	\N	2024-05-07 15:38:48	2024-05-07 15:38:48	1715067528Yjcs.mp3	\N		1	2024-05-07 15:40:02	2024-05-07 15:40:02	35
2967	\N	\N	2	\N	2024-05-07 15:39:10	2024-05-07 15:39:10	1715067551QCJy.mp3	\N		1	2024-05-07 15:40:02	2024-05-07 15:40:02	35
2968	\N	\N	2	\N	2024-05-07 15:39:28	2024-05-07 15:39:28	1715067569XmLj.mp3	\N		1	2024-05-07 15:40:02	2024-05-07 15:40:02	35
2969	\N	\N	2	\N	2024-05-07 15:52:13	2024-05-07 15:52:13	1715068334DhOE.mp3	\N		1	2024-05-07 16:00:02	2024-05-07 16:00:02	35
2970	\N	\N	2	1	2024-05-07 15:52:36	2024-05-07 15:52:37	17150683581J6J.mp3	\N		1	2024-05-07 16:00:02	2024-05-07 16:00:02	35
2971	\N	\N	2	\N	2024-05-07 15:53:44	2024-05-07 15:53:44	1715068425OU3d.mp3	\N		1	2024-05-07 16:00:02	2024-05-07 16:00:02	35
2972	\N	\N	2	\N	2024-05-07 15:54:59	2024-05-07 15:54:59	1715068500JkCT.mp3	\N		1	2024-05-07 16:00:02	2024-05-07 16:00:02	35
2973	\N	\N	2	\N	2024-05-07 16:04:53	2024-05-07 16:04:53	1715069093rGy5.mp3	\N		1	2024-05-07 16:10:02	2024-05-07 16:10:02	35
2974	\N	\N	2	1	2024-05-07 16:07:40	2024-05-07 16:07:41	1715069261hqqz.mp3	\N		1	2024-05-07 16:10:02	2024-05-07 16:10:02	35
2975	\N	\N	2	3	2024-05-07 16:09:05	2024-05-07 16:09:08	1715069349Q6Rr.mp3	\N		1	2024-05-07 16:10:02	2024-05-07 16:10:02	35
2976	\N	\N	2	2	2024-05-07 16:09:24	2024-05-07 16:09:26	1715069367o41m.mp3	\N		1	2024-05-07 16:10:02	2024-05-07 16:10:02	35
2977	\N	\N	2	2	2024-05-07 16:11:47	2024-05-07 16:11:49	17150695092X1v.mp3	\N		1	2024-05-07 16:20:03	2024-05-07 16:20:03	35
2978	\N	\N	2	\N	2024-05-07 16:47:45	2024-05-07 16:47:45	1715071666TfLi.mp3	\N		1	2024-05-07 16:50:03	2024-05-07 16:50:03	35
2979	\N	\N	2	\N	2024-05-07 16:48:31	2024-05-07 16:48:31	1715071712ZBpQ.mp3	\N		1	2024-05-07 16:50:03	2024-05-07 16:50:03	35
2980	\N	\N	2	\N	2024-05-07 16:49:01	2024-05-07 16:49:01	1715071742XsvH.mp3	\N		1	2024-05-07 16:50:03	2024-05-07 16:50:03	35
2981	\N	\N	2	\N	2024-05-07 16:50:00	2024-05-07 16:50:00	17150718011jB5.mp3	\N		1	2024-05-07 16:50:03	2024-05-07 16:50:03	35
2982	\N	\N	2	\N	2024-05-07 16:50:34	2024-05-07 16:50:34	1715071834vCC4.mp3	\N		1	2024-05-07 17:00:03	2024-05-07 17:00:03	35
2983	\N	\N	2	2	2024-05-07 17:06:41	2024-05-07 17:06:43	1715072803JeDX.mp3	\N		1	2024-05-07 17:10:02	2024-05-07 17:10:02	35
2984	\N	\N	2	\N	2024-05-07 17:16:27	2024-05-07 17:16:27	1715073388Cro4.mp3	\N		1	2024-05-07 17:20:03	2024-05-07 17:20:03	35
2985	\N	\N	2	\N	2024-05-07 17:17:53	2024-05-07 17:17:53	1715073474dF9V.mp3	\N		1	2024-05-07 17:20:03	2024-05-07 17:20:03	35
2986	\N	\N	2	3	2024-05-08 11:13:25	2024-05-08 11:13:28	17151380096JJN.mp3	\N		1	2024-05-08 11:20:02	2024-05-08 11:20:02	35
2987	\N	\N	2	2	2024-05-08 11:14:27	2024-05-08 11:14:29	1715138070g5dE.mp3	\N		1	2024-05-08 11:20:02	2024-05-08 11:20:02	35
2988	\N	\N	2	3	2024-05-08 11:14:44	2024-05-08 11:14:47	1715138088BC1M.mp3	\N		1	2024-05-08 11:20:02	2024-05-08 11:20:02	35
2989	\N	\N	2	1	2024-05-08 11:14:48	2024-05-08 11:14:49	1715138090ZVZt.mp3	\N		1	2024-05-08 11:20:02	2024-05-08 11:20:02	35
2990	\N	\N	2	3	2024-05-08 11:15:25	2024-05-08 11:15:28	1715138129frvI.mp3	\N		1	2024-05-08 11:20:02	2024-05-08 11:20:02	35
2991	\N	\N	2	1	2024-05-08 11:16:49	2024-05-08 11:16:50	1715138211qSgu.mp3	\N		1	2024-05-08 11:20:02	2024-05-08 11:20:02	35
2992	\N	\N	2	1	2024-05-14 12:51:08	2024-05-14 12:51:09	1715662270naOa.mp3	\N		1	2024-05-14 13:00:02	2024-05-14 13:00:02	35
2993	\N	\N	2	2	2024-05-14 13:07:38	2024-05-14 13:07:40	1715663261WP5O.mp3	\N		1	2024-05-14 13:10:02	2024-05-14 13:10:02	35
2994	\N	\N	2	2	2024-05-14 13:07:42	2024-05-14 13:07:44	1715663264GoXg.mp3	\N		1	2024-05-14 13:10:02	2024-05-14 13:10:02	35
2995	\N	\N	2	2	2024-05-14 13:16:21	2024-05-14 13:16:23	17156637834hf0.mp3	\N		1	2024-05-14 13:20:02	2024-05-14 13:20:02	35
2996	\N	\N	2	2	2024-05-14 13:19:24	2024-05-14 13:19:26	1715663967iThJ.mp3	\N		1	2024-05-14 13:20:02	2024-05-14 13:20:02	35
2997	\N	\N	2	1	2024-05-14 13:19:28	2024-05-14 13:19:29	1715663970oxlp.mp3	\N		1	2024-05-14 13:20:02	2024-05-14 13:20:02	35
2998	\N	\N	2	3	2024-05-14 13:19:44	2024-05-14 13:19:47	1715663987EPbB.mp3	\N		1	2024-05-14 13:20:02	2024-05-14 13:20:02	35
2999	\N	\N	2	1	2024-05-14 13:20:49	2024-05-14 13:20:50	1715664051McvK.mp3	\N		1	2024-05-14 13:30:03	2024-05-14 13:30:03	35
3000	\N	\N	2	3	2024-05-14 13:20:54	2024-05-14 13:20:57	17156640584kpO.mp3	\N		1	2024-05-14 13:30:03	2024-05-14 13:30:03	35
3001	\N	\N	2	3	2024-05-14 13:29:56	2024-05-14 13:29:59	1715664599njye.mp3	\N		1	2024-05-14 13:30:03	2024-05-14 13:30:03	35
3002	\N	\N	2	2	2024-05-14 13:30:33	2024-05-14 13:30:35	1715664635KQcd.mp3	\N		1	2024-05-14 13:40:03	2024-05-14 13:40:03	35
3003	\N	\N	2	1	2024-05-14 13:33:37	2024-05-14 13:33:38	1715664818XcFX.mp3	\N		1	2024-05-14 13:40:03	2024-05-14 13:40:03	35
3004	\N	\N	2	2	2024-05-14 13:57:03	2024-05-14 13:57:05	1715666226n1t6.mp3	\N		1	2024-05-14 14:00:02	2024-05-14 14:00:02	35
3005	\N	\N	2	\N	2024-05-14 13:57:09	2024-05-14 13:57:09	1715666230ZYC6.mp3	\N		1	2024-05-14 14:00:02	2024-05-14 14:00:02	35
3006	\N	\N	2	2	2024-05-14 14:08:27	2024-05-14 14:08:29	17156669105KDl.mp3	\N		1	2024-05-14 14:10:02	2024-05-14 14:10:02	35
3007	\N	\N	2	\N	2024-05-14 14:14:20	2024-05-14 14:14:20	1715667261tqyU.mp3	\N		1	2024-05-14 14:20:02	2024-05-14 14:20:02	35
3008	\N	\N	2	1	2024-05-14 14:47:53	2024-05-14 14:47:54	1715669274gixj.mp3	\N		1	2024-05-14 14:50:03	2024-05-14 14:50:03	35
3009	\N	\N	2	2	2024-05-14 15:46:42	2024-05-14 15:46:44	1715672805z58g.mp3	\N		1	2024-05-14 15:50:03	2024-05-14 15:50:03	35
3010	\N	\N	2	2	2024-05-14 15:46:46	2024-05-14 15:46:48	1715672808Fksk.mp3	\N		1	2024-05-14 15:50:03	2024-05-14 15:50:03	35
3011	\N	\N	2	3	2024-05-14 15:46:50	2024-05-14 15:46:53	1715672814ErtK.mp3	\N		1	2024-05-14 15:50:03	2024-05-14 15:50:03	35
3012	\N	\N	2	1	2024-05-20 15:00:07	2024-05-20 15:00:08	171618840814NR.mp3	\N		1	2024-05-20 15:10:03	2024-05-20 15:10:03	35
3013	\N	\N	2	\N	2024-05-21 14:49:00	2024-05-21 14:49:00	1716274141nqM2.mp3	\N		1	2024-05-21 14:50:03	2024-05-21 14:50:03	35
3014	\N	\N	2	\N	2024-05-21 14:49:01	2024-05-21 14:49:01	1716274141izpr.mp3	\N		1	2024-05-21 14:50:03	2024-05-21 14:50:03	35
3015	\N	\N	2	2	2024-05-21 15:18:47	2024-05-21 15:18:49	1716275930zmfZ.mp3	\N		1	2024-05-21 15:20:03	2024-05-21 15:20:03	35
3016	\N	\N	2	1	2024-05-21 15:18:51	2024-05-21 15:18:52	1716275932wxQq.mp3	\N		1	2024-05-21 15:20:03	2024-05-21 15:20:03	35
3017	\N	\N	2	\N	2024-05-21 17:23:40	2024-05-21 17:23:40	1716283421vhJD.mp3	\N		1	2024-05-21 17:30:02	2024-05-21 17:30:02	35
3018	\N	\N	2	1	2024-05-23 11:32:18	2024-05-23 11:32:19	1716435139YGdd.mp3	\N		1	2024-05-23 11:40:02	2024-05-23 11:40:02	35
3019	\N	\N	2	1	2024-05-23 11:32:20	2024-05-23 11:32:21	1716435142cJha.mp3	\N		1	2024-05-23 11:40:02	2024-05-23 11:40:02	35
3020	\N	\N	2	2	2024-05-23 11:32:23	2024-05-23 11:32:25	1716435146CJZ9.mp3	\N		1	2024-05-23 11:40:02	2024-05-23 11:40:02	35
3021	\N	\N	2	\N	2024-05-23 11:32:29	2024-05-23 11:32:29	1716435149dVaN.mp3	\N		1	2024-05-23 11:40:02	2024-05-23 11:40:02	35
3022	\N	\N	2	2	2024-05-23 11:32:30	2024-05-23 11:32:32	1716435153ZKKk.mp3	\N		1	2024-05-23 11:40:02	2024-05-23 11:40:02	35
3023	\N	\N	2	3	2024-05-23 11:32:33	2024-05-23 11:32:36	1716435156O3ny.mp3	\N		1	2024-05-23 11:40:02	2024-05-23 11:40:02	35
3024	\N	\N	2	1	2024-05-23 11:32:36	2024-05-23 11:32:37	1716435158Tx2U.mp3	\N		1	2024-05-23 11:40:02	2024-05-23 11:40:02	35
3025	\N	\N	2	\N	2024-05-23 11:32:47	2024-05-23 11:32:47	1716435168Aj8R.mp3	\N		1	2024-05-23 11:40:02	2024-05-23 11:40:02	35
3026	\N	\N	2	1	2024-05-23 11:33:10	2024-05-23 11:33:11	1716435192tGQm.mp3	\N		1	2024-05-23 11:40:02	2024-05-23 11:40:02	35
3027	\N	\N	2	1	2024-05-23 11:33:18	2024-05-23 11:33:19	1716435200ou5d.mp3	\N		1	2024-05-23 11:40:02	2024-05-23 11:40:02	35
3028	\N	\N	2	1	2024-05-23 11:33:27	2024-05-23 11:33:28	1716435209xzX1.mp3	\N		1	2024-05-23 11:40:02	2024-05-23 11:40:02	35
3029	\N	\N	2	3	2024-05-23 11:33:48	2024-05-23 11:33:51	17164352328iNv.mp3	\N		1	2024-05-23 11:40:02	2024-05-23 11:40:02	35
3030	\N	\N	2	12	2024-05-23 11:34:03	2024-05-23 11:34:15	1716435255cxVW.mp3	\N		1	2024-05-23 11:40:02	2024-05-23 11:40:02	35
3031	\N	\N	2	8	2024-05-23 11:34:33	2024-05-23 11:34:41	17164352811LKs.mp3	\N		1	2024-05-23 11:40:02	2024-05-23 11:40:02	35
3032	\N	\N	2	1	2024-05-23 11:34:44	2024-05-23 11:34:45	1716435285OzmO.mp3	\N		1	2024-05-23 11:40:02	2024-05-23 11:40:02	35
3033	\N	\N	2	8	2024-05-23 11:36:02	2024-05-23 11:36:10	1716435370IVmU.mp3	\N		1	2024-05-23 11:40:02	2024-05-23 11:40:02	35
3034	\N	\N	2	3	2024-05-23 11:36:27	2024-05-23 11:36:30	17164353909QWZ.mp3	\N		1	2024-05-23 11:40:02	2024-05-23 11:40:02	35
3035	\N	\N	2	1	2024-05-23 11:36:43	2024-05-23 11:36:44	17164354049CWg.mp3	\N		1	2024-05-23 11:40:02	2024-05-23 11:40:02	35
3036	\N	\N	2	5	2024-05-23 11:36:59	2024-05-23 11:37:04	17164354256hCm.mp3	\N		1	2024-05-23 11:40:02	2024-05-23 11:40:02	35
3037	\N	\N	2	10	2024-05-23 11:38:17	2024-05-23 11:38:27	1716435508sQpG.mp3	\N		1	2024-05-23 11:40:02	2024-05-23 11:40:02	35
3038	\N	\N	2	2	2024-05-23 11:38:28	2024-05-23 11:38:30	1716435510oVPn.mp3	\N		1	2024-05-23 11:40:02	2024-05-23 11:40:02	35
3039	\N	\N	2	5	2024-05-23 11:38:44	2024-05-23 11:38:49	1716435531ujZ7.mp3	\N		1	2024-05-23 11:40:02	2024-05-23 11:40:02	35
3040	\N	\N	2	3	2024-05-23 11:42:42	2024-05-23 11:42:45	1716435766y0AC.mp3	\N		1	2024-05-23 11:50:02	2024-05-23 11:50:02	35
3041	\N	\N	2	4	2024-05-23 11:46:47	2024-05-23 11:46:51	1716436011TCxT.mp3	\N		1	2024-05-23 11:50:02	2024-05-23 11:50:02	35
3042	\N	\N	2	4	2024-05-23 11:46:52	2024-05-23 11:46:56	1716436016vbNW.mp3	\N		1	2024-05-23 11:50:02	2024-05-23 11:50:02	35
3043	\N	\N	2	1	2024-05-23 11:46:57	2024-05-23 11:46:58	1716436019h992.mp3	\N		1	2024-05-23 11:50:02	2024-05-23 11:50:02	35
3044	\N	\N	2	5	2024-05-23 11:47:46	2024-05-23 11:47:51	1716436072asn1.mp3	\N		1	2024-05-23 11:50:02	2024-05-23 11:50:02	35
3045	\N	\N	2	3	2024-05-23 11:47:55	2024-05-23 11:47:58	1716436078IDZa.mp3	\N		1	2024-05-23 11:50:02	2024-05-23 11:50:02	35
3046	\N	\N	2	2	2024-05-23 11:47:58	2024-05-23 11:48:00	1716436081GuVd.mp3	\N		1	2024-05-23 11:50:02	2024-05-23 11:50:02	35
3047	\N	\N	2	2	2024-05-23 11:48:25	2024-05-23 11:48:27	1716436107IsQb.mp3	\N		1	2024-05-23 11:50:02	2024-05-23 11:50:02	35
3048	\N	\N	2	1	2024-05-23 11:48:28	2024-05-23 11:48:29	1716436110xN1O.mp3	\N		1	2024-05-23 11:50:02	2024-05-23 11:50:02	35
3049	\N	\N	2	1	2024-05-23 11:49:03	2024-05-23 11:49:04	17164361453IOI.mp3	\N		1	2024-05-23 11:50:02	2024-05-23 11:50:02	35
3050	\N	\N	2	2	2024-05-23 11:49:05	2024-05-23 11:49:07	1716436147pM4q.mp3	\N		1	2024-05-23 11:50:02	2024-05-23 11:50:02	35
3051	\N	\N	2	1	2024-05-23 11:49:08	2024-05-23 11:49:09	1716436149Awel.mp3	\N		1	2024-05-23 11:50:02	2024-05-23 11:50:02	35
3052	\N	\N	2	1	2024-05-23 11:49:13	2024-05-23 11:49:14	1716436155AzXE.mp3	\N		1	2024-05-23 11:50:02	2024-05-23 11:50:02	35
3053	\N	\N	2	1	2024-05-23 11:49:14	2024-05-23 11:49:15	1716436156VrtE.mp3	\N		1	2024-05-23 11:50:02	2024-05-23 11:50:02	35
3054	\N	\N	2	1	2024-05-23 11:49:21	2024-05-23 11:49:22	1716436162tJQU.mp3	\N		1	2024-05-23 11:50:02	2024-05-23 11:50:02	35
3055	\N	\N	2	\N	2024-05-23 11:49:23	2024-05-23 11:49:23	17164361648Bd0.mp3	\N		1	2024-05-23 11:50:02	2024-05-23 11:50:02	35
3056	\N	\N	2	1	2024-05-23 11:49:27	2024-05-23 11:49:28	1716436169PT6l.mp3	\N		1	2024-05-23 11:50:02	2024-05-23 11:50:02	35
3057	\N	\N	2	\N	2024-05-23 11:49:34	2024-05-23 11:49:34	171643617534bB.mp3	\N		1	2024-05-23 11:50:02	2024-05-23 11:50:02	35
3058	\N	\N	2	1	2024-05-23 11:49:35	2024-05-23 11:49:36	1716436177AZEt.mp3	\N		1	2024-05-23 11:50:02	2024-05-23 11:50:02	35
3059	\N	\N	2	1	2024-05-23 11:49:48	2024-05-23 11:49:49	1716436189FIX1.mp3	\N		1	2024-05-23 11:50:02	2024-05-23 11:50:02	35
3060	\N	\N	2	1	2024-05-23 11:50:08	2024-05-23 11:50:09	1716436209XGu7.mp3	\N		1	2024-05-23 12:00:02	2024-05-23 12:00:02	35
3061	\N	\N	2	1	2024-05-23 11:50:21	2024-05-23 11:50:22	1716436222OLuN.mp3	\N		1	2024-05-23 12:00:02	2024-05-23 12:00:02	35
3062	\N	\N	2	\N	2024-05-23 11:50:29	2024-05-23 11:50:29	1716436230D0Tx.mp3	\N		1	2024-05-23 12:00:02	2024-05-23 12:00:02	35
3063	\N	\N	2	\N	2024-05-23 11:50:41	2024-05-23 11:50:41	1716436242S2O6.mp3	\N		1	2024-05-23 12:00:02	2024-05-23 12:00:02	35
3064	\N	\N	2	1	2024-05-23 11:51:05	2024-05-23 11:51:06	1716436266DUFm.mp3	\N		1	2024-05-23 12:00:02	2024-05-23 12:00:02	35
3065	\N	\N	2	1	2024-05-23 11:51:46	2024-05-23 11:51:47	1716436308LMyx.mp3	\N		1	2024-05-23 12:00:02	2024-05-23 12:00:02	35
3066	\N	\N	2	5	2024-05-23 11:51:48	2024-05-23 11:51:53	17164363149G1k.mp3	\N		1	2024-05-23 12:00:02	2024-05-23 12:00:02	35
3067	\N	\N	2	1	2024-05-23 11:52:14	2024-05-23 11:52:15	1716436336pfMA.mp3	\N		1	2024-05-23 12:00:02	2024-05-23 12:00:02	35
3068	\N	\N	2	3	2024-05-23 11:52:40	2024-05-23 11:52:43	1716436363JHkx.mp3	\N		1	2024-05-23 12:00:02	2024-05-23 12:00:02	35
3069	\N	\N	2	2	2024-05-23 11:53:19	2024-05-23 11:53:21	1716436402gTZ3.mp3	\N		1	2024-05-23 12:00:02	2024-05-23 12:00:02	35
3070	\N	\N	2	2	2024-05-23 11:53:34	2024-05-23 11:53:36	1716436417eIxe.mp3	\N		1	2024-05-23 12:00:02	2024-05-23 12:00:02	35
3071	\N	\N	2	3	2024-05-23 11:54:32	2024-05-23 11:54:35	1716436476j9JE.mp3	\N		1	2024-05-23 12:00:02	2024-05-23 12:00:02	35
3072	\N	\N	2	2	2024-05-23 11:54:46	2024-05-23 11:54:48	1716436489pXuc.mp3	\N		1	2024-05-23 12:00:02	2024-05-23 12:00:02	35
3073	\N	\N	2	3	2024-05-23 11:54:49	2024-05-23 11:54:52	17164364927TnP.mp3	\N		1	2024-05-23 12:00:02	2024-05-23 12:00:02	35
3074	\N	\N	2	2	2024-05-23 11:54:53	2024-05-23 11:54:55	1716436496Ad0g.mp3	\N		1	2024-05-23 12:00:02	2024-05-23 12:00:02	35
3075	\N	\N	2	4	2024-05-23 11:55:20	2024-05-23 11:55:24	1716436525vAVV.mp3	\N		1	2024-05-23 12:00:02	2024-05-23 12:00:02	35
3076	\N	\N	2	2	2024-05-23 12:04:40	2024-05-23 12:04:42	1716437082Q1aP.mp3	\N		1	2024-05-23 12:10:03	2024-05-23 12:10:03	35
3077	\N	\N	2	1	2024-05-23 12:05:04	2024-05-23 12:05:05	1716437106n6eg.mp3	\N		1	2024-05-23 12:10:03	2024-05-23 12:10:03	35
3078	\N	\N	2	2	2024-05-23 12:05:06	2024-05-23 12:05:08	1716437109tZlo.mp3	\N		1	2024-05-23 12:10:03	2024-05-23 12:10:03	35
3079	\N	\N	2	1	2024-05-23 12:05:20	2024-05-23 12:05:21	1716437122jSa3.mp3	\N		1	2024-05-23 12:10:03	2024-05-23 12:10:03	35
3080	\N	\N	2	1	2024-05-23 12:05:36	2024-05-23 12:05:37	1716437138Hcfp.mp3	\N		1	2024-05-23 12:10:03	2024-05-23 12:10:03	35
3081	\N	\N	2	2	2024-05-23 12:05:39	2024-05-23 12:05:41	1716437142geOG.mp3	\N		1	2024-05-23 12:10:03	2024-05-23 12:10:03	35
3082	\N	\N	2	\N	2024-05-23 12:06:06	2024-05-23 12:06:06	1716437167138x.mp3	\N		1	2024-05-23 12:10:03	2024-05-23 12:10:03	35
3083	\N	\N	2	\N	2024-05-23 12:06:07	2024-05-23 12:06:07	1716437167UTnH.mp3	\N		1	2024-05-23 12:10:03	2024-05-23 12:10:03	35
3084	\N	\N	2	1	2024-05-23 12:06:15	2024-05-23 12:06:16	1716437176whB0.mp3	\N		1	2024-05-23 12:10:03	2024-05-23 12:10:03	35
3085	\N	\N	2	2	2024-05-23 12:06:31	2024-05-23 12:06:33	1716437194YKLP.mp3	\N		1	2024-05-23 12:10:03	2024-05-23 12:10:03	35
3086	\N	\N	2	1	2024-05-23 12:07:06	2024-05-23 12:07:07	1716437228eyre.mp3	\N		1	2024-05-23 12:10:03	2024-05-23 12:10:03	35
3087	\N	\N	2	\N	2024-05-23 14:13:41	2024-05-23 14:13:41	1716444833GmhQ.mp3	\N		1	2024-05-23 14:20:03	2024-05-23 14:20:03	35
3088	\N	\N	2	\N	2024-05-23 14:13:52	2024-05-23 14:13:52	1716444833CCi3.mp3	\N		1	2024-05-23 14:20:03	2024-05-23 14:20:03	35
3089	\N	\N	2	\N	2024-05-23 16:06:04	2024-05-23 16:06:04	1716451565IFZj.mp3	\N		1	2024-05-23 16:10:02	2024-05-23 16:10:02	35
3090	\N	\N	2	\N	2024-05-24 14:57:18	2024-05-24 14:57:18	1716533840ZX0u.mp3	\N		1	2024-05-24 15:00:03	2024-05-24 15:00:03	35
3091	\N	\N	2	3	2024-05-24 14:57:20	2024-05-24 14:57:23	1716533844gEQj.mp3	\N		1	2024-05-24 15:00:03	2024-05-24 15:00:03	35
3092	\N	\N	2	1	2024-05-24 14:57:36	2024-05-24 14:57:37	17165338589ioy.mp3	\N		1	2024-05-24 15:00:03	2024-05-24 15:00:03	35
3093	\N	\N	2	\N	2024-05-28 18:12:34	2024-05-28 18:12:34	1716891155nNKK.mp3	\N		1	2024-05-28 18:20:03	2024-05-28 18:20:03	35
3094	\N	\N	2	3	2024-05-28 20:14:27	2024-05-28 20:14:30	1716898470dFej.mp3	\N		1	2024-05-28 20:20:02	2024-05-28 20:20:02	35
3095	\N	\N	2	1	2024-05-28 20:14:43	2024-05-28 20:14:44	1716898485J2ae.mp3	\N		1	2024-05-28 20:20:02	2024-05-28 20:20:02	35
3096	\N	\N	2	3	2024-05-28 20:14:49	2024-05-28 20:14:52	17168984941H1w.mp3	\N		1	2024-05-28 20:20:02	2024-05-28 20:20:02	35
3097	\N	\N	2	4	2024-05-28 20:14:58	2024-05-28 20:15:02	1716898503p4rX.mp3	\N		1	2024-05-28 20:20:02	2024-05-28 20:20:02	35
3098	\N	\N	2	2	2024-05-28 20:15:08	2024-05-28 20:15:10	1716898511SC1I.mp3	\N		1	2024-05-28 20:20:02	2024-05-28 20:20:02	35
3099	\N	\N	2	2	2024-05-28 20:24:57	2024-05-28 20:24:59	1716899100bE5M.mp3	\N		1	2024-05-28 20:30:03	2024-05-28 20:30:03	35
3100	\N	\N	2	2	2024-05-28 20:25:09	2024-05-28 20:25:11	1716899111SfPA.mp3	\N		1	2024-05-28 20:30:03	2024-05-28 20:30:03	35
3101	\N	\N	2	2	2024-05-28 20:25:50	2024-05-28 20:25:52	1716899153Ot8a.mp3	\N		1	2024-05-28 20:30:03	2024-05-28 20:30:03	35
3102	\N	\N	2	\N	2024-05-28 20:25:58	2024-05-28 20:25:58	1716899159rdLa.mp3	\N		1	2024-05-28 20:30:03	2024-05-28 20:30:03	35
3103	\N	\N	2	2	2024-05-28 20:26:03	2024-05-28 20:26:05	1716899167RswI.mp3	\N		1	2024-05-28 20:30:03	2024-05-28 20:30:03	35
3104	\N	\N	2	2	2024-05-28 21:16:23	2024-05-28 21:16:25	1716902186HwoG.mp3	\N		1	2024-05-28 21:20:08	2024-05-28 21:20:08	35
3105	\N	\N	2	\N	2024-05-28 22:32:33	2024-05-28 22:32:33	1716906754dCtV.mp3	\N		1	2024-05-28 22:40:03	2024-05-28 22:40:03	35
3106	\N	\N	2	\N	2024-05-28 23:02:10	2024-05-28 23:02:10	1716908531OWws.mp3	\N		1	2024-05-28 23:10:02	2024-05-28 23:10:02	35
3107	\N	\N	2	4	2024-05-29 11:52:12	2024-05-29 11:52:16	1716954736aSSu.mp3	\N		1	2024-05-29 12:00:03	2024-05-29 12:00:03	35
3108	\N	\N	2	2	2024-05-29 11:52:18	2024-05-29 11:52:20	1716954741eMos.mp3	\N		1	2024-05-29 12:00:03	2024-05-29 12:00:03	35
3109	\N	\N	2	1	2024-05-29 15:01:58	2024-05-29 15:01:59	1716966120eeKQ.mp3	\N		1	2024-05-29 15:10:02	2024-05-29 15:10:02	35
3110	\N	\N	2	1	2024-05-29 15:03:02	2024-05-29 15:03:03	17169661830Q0j.mp3	\N		1	2024-05-29 15:10:02	2024-05-29 15:10:02	35
3111	\N	\N	2	3	2024-05-29 18:14:42	2024-05-29 18:14:45	1716977685PnZm.mp3	\N		1	2024-05-29 18:20:02	2024-05-29 18:20:02	35
3112	\N	\N	2	2	2024-05-29 18:15:20	2024-05-29 18:15:22	171697772484DA.mp3	\N		1	2024-05-29 18:20:02	2024-05-29 18:20:02	35
3113	\N	\N	2	\N	2024-05-29 18:23:09	2024-05-29 18:23:09	1716978191gwhI.mp3	\N		1	2024-05-29 18:30:02	2024-05-29 18:30:02	35
3114	\N	\N	2	1	2024-05-30 16:36:24	2024-05-30 16:36:25	17170581864Eoj.mp3	\N		1	2024-05-30 16:40:02	2024-05-30 16:40:02	35
3115	\N	\N	2	\N	2024-05-30 18:01:24	2024-05-30 18:01:24	1717063285rjJM.mp3	\N		1	2024-05-30 18:10:02	2024-05-30 18:10:02	35
3116	\N	\N	2	4	2024-05-30 18:18:08	2024-05-30 18:18:12	1717064293C8i3.mp3	\N		1	2024-05-30 18:20:03	2024-05-30 18:20:03	35
3117	\N	\N	2	4	2024-05-30 18:18:18	2024-05-30 18:18:22	1717064303vgbo.mp3	\N		1	2024-05-30 18:20:03	2024-05-30 18:20:03	35
3118	\N	\N	2	3	2024-05-30 18:18:43	2024-05-30 18:18:46	1717064327EM2z.mp3	\N		1	2024-05-30 18:20:03	2024-05-30 18:20:03	35
3119	\N	\N	2	1	2024-05-30 18:31:51	2024-05-30 18:31:52	1717065113wIHj.mp3	\N		1	2024-05-30 18:40:02	2024-05-30 18:40:02	35
3120	\N	\N	2	2	2024-05-30 18:32:32	2024-05-30 18:32:34	1717065155aikU.mp3	\N		1	2024-05-30 18:40:02	2024-05-30 18:40:02	35
3121	\N	\N	2	1	2024-05-30 18:32:39	2024-05-30 18:32:40	1717065160PgMP.mp3	\N		1	2024-05-30 18:40:02	2024-05-30 18:40:02	35
3122	\N	\N	2	4	2024-05-30 18:32:56	2024-05-30 18:33:00	1717065180ApSR.mp3	\N		1	2024-05-30 18:40:02	2024-05-30 18:40:02	35
3123	\N	\N	2	7	2024-05-30 18:33:07	2024-05-30 18:33:14	1717065195gcjr.mp3	\N		1	2024-05-30 18:40:02	2024-05-30 18:40:02	35
3124	\N	\N	2	\N	2024-05-30 19:04:13	2024-05-30 19:04:13	1717067054KbAG.mp3	\N		1	2024-05-30 19:10:03	2024-05-30 19:10:03	35
3125	\N	\N	2	\N	2024-06-03 09:25:21	2024-06-03 09:25:21	17173779221XAN.mp3	\N		1	2024-06-03 09:30:03	2024-06-03 09:30:03	35
3126	\N	\N	2	2	2024-06-03 10:14:43	2024-06-03 10:14:45	1717380886D3aL.mp3	\N		1	2024-06-03 10:20:02	2024-06-03 10:20:02	35
3127	\N	\N	2	3	2024-06-03 10:17:45	2024-06-03 10:17:48	1717381069KsNo.mp3	\N		1	2024-06-03 10:20:02	2024-06-03 10:20:02	35
3128	\N	\N	2	3	2024-06-03 10:18:44	2024-06-03 10:18:47	1717381128L2j8.mp3	\N		1	2024-06-03 10:20:02	2024-06-03 10:20:02	35
3129	\N	\N	2	1	2024-06-24 09:15:17	2024-06-24 09:15:18	1719191718mVR1.mp3	\N		1	2024-06-24 09:20:02	2024-06-24 09:20:02	35
3130	\N	\N	2	2	2024-06-24 09:16:12	2024-06-24 09:16:14	1719191776ij6u.mp3	\N		1	2024-06-24 09:20:02	2024-06-24 09:20:02	35
3131	\N	\N	2	1	2024-06-24 09:16:19	2024-06-24 09:16:20	1719191781FeFs.mp3	\N		1	2024-06-24 09:20:02	2024-06-24 09:20:02	35
3132	\N	\N	2	\N	2024-06-24 09:16:22	2024-06-24 09:16:22	1719191783nIz4.mp3	\N		1	2024-06-24 09:20:02	2024-06-24 09:20:02	35
3133	\N	\N	2	2	2024-06-24 09:16:40	2024-06-24 09:16:42	17191918032l2b.mp3	\N		1	2024-06-24 09:20:02	2024-06-24 09:20:02	35
3134	\N	\N	2	1	2024-06-24 09:16:53	2024-06-24 09:16:54	1719191815eyqa.mp3	\N		1	2024-06-24 09:20:02	2024-06-24 09:20:02	35
3135	\N	\N	2	2	2024-06-24 09:16:55	2024-06-24 09:16:57	1719191818ShjG.mp3	\N		1	2024-06-24 09:20:02	2024-06-24 09:20:02	35
3136	\N	\N	2	2	2024-06-24 09:17:06	2024-06-24 09:17:08	1719191829YIVC.mp3	\N		1	2024-06-24 09:20:02	2024-06-24 09:20:02	35
3137	\N	\N	2	2	2024-06-24 09:17:10	2024-06-24 09:17:12	1719191833MZhA.mp3	\N		1	2024-06-24 09:20:02	2024-06-24 09:20:02	35
3138	\N	\N	2	\N	2024-06-24 09:17:23	2024-06-24 09:17:23	1719191844Vp28.mp3	\N		1	2024-06-24 09:20:02	2024-06-24 09:20:02	35
3139	\N	\N	2	2	2024-06-24 09:17:37	2024-06-24 09:17:39	1719191860dhD8.mp3	\N		1	2024-06-24 09:20:02	2024-06-24 09:20:02	35
3140	\N	\N	2	2	2024-06-24 09:17:40	2024-06-24 09:17:42	1719191863hbnB.mp3	\N		1	2024-06-24 09:20:02	2024-06-24 09:20:02	35
3141	\N	\N	2	2	2024-06-24 09:17:50	2024-06-24 09:17:52	1719191872Om4A.mp3	\N		1	2024-06-24 09:20:02	2024-06-24 09:20:02	35
3142	\N	\N	2	2	2024-06-24 09:17:53	2024-06-24 09:17:55	1719191875WkOI.mp3	\N		1	2024-06-24 09:20:02	2024-06-24 09:20:02	35
3143	\N	\N	2	2	2024-06-24 09:18:06	2024-06-24 09:18:08	17191918886B9G.mp3	\N		1	2024-06-24 09:20:02	2024-06-24 09:20:02	35
3144	\N	\N	2	1	2024-06-24 09:18:17	2024-06-24 09:18:18	1719191899tqmJ.mp3	\N		1	2024-06-24 09:20:02	2024-06-24 09:20:02	35
3145	\N	\N	2	2	2024-06-24 09:21:57	2024-06-24 09:21:59	17191921206C7p.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3146	\N	\N	2	2	2024-06-24 09:22:10	2024-06-24 09:22:12	1719192133RmPJ.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3147	\N	\N	2	2	2024-06-24 09:22:15	2024-06-24 09:22:17	1719192138UgbT.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3148	\N	\N	2	3	2024-06-24 09:22:27	2024-06-24 09:22:30	1719192151dQGO.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3149	\N	\N	2	2	2024-06-24 09:22:32	2024-06-24 09:22:34	1719192155brZ4.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3150	\N	\N	2	2	2024-06-24 09:22:38	2024-06-24 09:22:40	1719192161yfaU.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3151	\N	\N	2	4	2024-06-24 09:23:03	2024-06-24 09:23:07	1719192188WPo2.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3152	\N	\N	2	2	2024-06-24 09:23:33	2024-06-24 09:23:35	1719192216D6jw.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3153	\N	\N	2	3	2024-06-24 09:23:44	2024-06-24 09:23:47	1719192228p0ib.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3154	\N	\N	2	2	2024-06-24 09:23:56	2024-06-24 09:23:58	1719192238Niti.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3155	\N	\N	2	2	2024-06-24 09:23:59	2024-06-24 09:24:01	1719192242o2it.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3156	\N	\N	2	3	2024-06-24 09:24:02	2024-06-24 09:24:05	1719192245QbFh.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3157	\N	\N	2	4	2024-06-24 09:24:06	2024-06-24 09:24:10	1719192250k3Xv.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3158	\N	\N	2	3	2024-06-24 09:24:13	2024-06-24 09:24:16	1719192256lNXR.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3159	\N	\N	2	2	2024-06-24 09:24:22	2024-06-24 09:24:24	1719192264hvkK.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3160	\N	\N	2	4	2024-06-24 09:24:25	2024-06-24 09:24:29	1719192269CwLn.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3161	\N	\N	2	4	2024-06-24 09:24:34	2024-06-24 09:24:38	1719192279jpjK.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3162	\N	\N	2	3	2024-06-24 09:24:40	2024-06-24 09:24:43	1719192283V17g.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3163	\N	\N	2	1	2024-06-24 09:24:52	2024-06-24 09:24:53	1719192293My3E.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3164	\N	\N	2	3	2024-06-24 09:24:57	2024-06-24 09:25:00	1719192301p3za.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3165	\N	\N	2	3	2024-06-24 09:25:02	2024-06-24 09:25:05	1719192305OKJU.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3166	\N	\N	2	2	2024-06-24 09:25:06	2024-06-24 09:25:08	1719192309Iedi.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3167	\N	\N	2	2	2024-06-24 09:25:09	2024-06-24 09:25:11	1719192311EspV.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3168	\N	\N	2	3	2024-06-24 09:25:12	2024-06-24 09:25:15	1719192315rTip.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3169	\N	\N	2	3	2024-06-24 09:25:16	2024-06-24 09:25:19	1719192319gVMM.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3170	\N	\N	2	4	2024-06-24 09:25:21	2024-06-24 09:25:25	1719192326xmaV.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3171	\N	\N	2	2	2024-06-24 09:25:27	2024-06-24 09:25:29	1719192329LsSq.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3172	\N	\N	2	8	2024-06-24 09:25:30	2024-06-24 09:25:38	1719192339oLqn.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3173	\N	\N	2	2	2024-06-24 09:25:39	2024-06-24 09:25:41	1719192342LFN1.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3174	\N	\N	2	2	2024-06-24 09:25:43	2024-06-24 09:25:45	1719192346rboH.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3175	\N	\N	2	2	2024-06-24 09:25:49	2024-06-24 09:25:51	1719192351zeya.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3176	\N	\N	2	2	2024-06-24 09:25:52	2024-06-24 09:25:54	17191923550y0U.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3177	\N	\N	2	2	2024-06-24 09:25:55	2024-06-24 09:25:57	1719192358qMFG.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3178	\N	\N	2	1	2024-06-24 09:26:01	2024-06-24 09:26:02	1719192363f75t.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3179	\N	\N	2	\N	2024-06-24 09:26:02	2024-06-24 09:26:02	1719192363Ql6R.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3180	\N	\N	2	5	2024-06-24 09:26:03	2024-06-24 09:26:08	17191923683azZ.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3181	\N	\N	2	2	2024-06-24 09:26:08	2024-06-24 09:26:10	1719192371dxUq.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3182	\N	\N	2	2	2024-06-24 09:26:13	2024-06-24 09:26:15	1719192375i9WE.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3183	\N	\N	2	2	2024-06-24 09:26:18	2024-06-24 09:26:20	1719192381Ymv8.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3184	\N	\N	2	3	2024-06-24 09:26:22	2024-06-24 09:26:25	17191923854Ie3.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3185	\N	\N	2	3	2024-06-24 09:26:25	2024-06-24 09:26:28	1719192389LPfk.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3186	\N	\N	2	1	2024-06-24 09:26:30	2024-06-24 09:26:31	17191923923vFn.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3187	\N	\N	2	\N	2024-06-24 09:26:35	2024-06-24 09:26:35	17191923969wam.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3188	\N	\N	2	1	2024-06-24 09:26:37	2024-06-24 09:26:38	1719192399qawT.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3189	\N	\N	2	2	2024-06-24 09:26:40	2024-06-24 09:26:42	1719192402mbYt.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3190	\N	\N	2	2	2024-06-24 09:26:43	2024-06-24 09:26:45	1719192406yy9I.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3191	\N	\N	2	2	2024-06-24 09:26:46	2024-06-24 09:26:48	1719192408S0mF.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3192	\N	\N	2	\N	2024-06-24 09:26:53	2024-06-24 09:26:53	1719192414wZ1A.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3193	\N	\N	2	\N	2024-06-24 09:26:53	2024-06-24 09:26:53	1719192414UZLR.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3194	\N	\N	2	1	2024-06-24 09:26:55	2024-06-24 09:26:56	1719192417Rjvy.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3195	\N	\N	2	\N	2024-06-24 09:26:56	2024-06-24 09:26:56	1719192417T4sE.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3196	\N	\N	2	\N	2024-06-24 09:27:04	2024-06-24 09:27:04	1719192425zPYQ.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3197	\N	\N	2	1	2024-06-24 09:27:04	2024-06-24 09:27:05	1719192426koCH.mp3	\N		1	2024-06-24 09:30:03	2024-06-24 09:30:03	35
3198	\N	\N	2	742	2024-06-24 09:25:59	2024-06-24 09:38:21	1719193102xPjU.mp3	\N		1	2024-06-24 09:40:02	2024-06-24 09:40:02	35
3199	\N	\N	2	763	2024-06-24 09:26:22	2024-06-24 09:39:05	1719193145Oesn.mp3	\N		1	2024-06-24 09:40:02	2024-06-24 09:40:02	35
3200	\N	\N	2	787	2024-06-24 09:26:52	2024-06-24 09:39:59	1719193200jcv2.mp3	\N		1	2024-06-24 09:40:02	2024-06-24 09:40:02	35
3201	\N	\N	2	795	2024-06-24 09:26:55	2024-06-24 09:40:10	1719193210ERtS.mp3	\N		1	2024-06-24 09:50:02	2024-06-24 09:50:02	35
3202	\N	\N	2	\N	2024-06-24 10:19:03	2024-06-24 10:19:03	1719195544jdsK.mp3	\N		1	2024-06-24 10:20:02	2024-06-24 10:20:02	35
3203	\N	\N	2	3	2024-06-24 10:19:26	2024-06-24 10:19:29	1719195569hbdA.mp3	\N		1	2024-06-24 10:20:02	2024-06-24 10:20:02	35
3204	\N	\N	2	1	2024-06-24 10:19:38	2024-06-24 10:19:39	1719195579yLAW.mp3	\N		1	2024-06-24 10:20:02	2024-06-24 10:20:02	35
3205	\N	\N	2	2	2024-06-24 10:19:47	2024-06-24 10:19:49	17191955906IrO.mp3	\N		1	2024-06-24 10:20:02	2024-06-24 10:20:02	35
3206	\N	\N	2	3	2024-06-24 10:19:50	2024-06-24 10:19:53	1719195593NF94.mp3	\N		1	2024-06-24 10:20:02	2024-06-24 10:20:02	35
3207	\N	\N	2	4	2024-06-24 10:19:55	2024-06-24 10:19:59	1719195600Nzzv.mp3	\N		1	2024-06-24 10:20:02	2024-06-24 10:20:02	35
3208	\N	\N	2	1	2024-06-24 10:20:01	2024-06-24 10:20:02	1719195603xWij.mp3	\N		1	2024-06-24 10:30:02	2024-06-24 10:30:02	35
3209	\N	\N	2	1	2024-06-24 10:20:04	2024-06-24 10:20:05	1719195605bRkF.mp3	\N		1	2024-06-24 10:30:02	2024-06-24 10:30:02	35
3210	\N	\N	2	\N	2024-06-24 10:20:05	2024-06-24 10:20:05	17191956069IUy.mp3	\N		1	2024-06-24 10:30:02	2024-06-24 10:30:02	35
3211	\N	\N	2	2	2024-06-24 10:20:09	2024-06-24 10:20:11	1719195612TuMa.mp3	\N		1	2024-06-24 10:30:02	2024-06-24 10:30:02	35
3212	\N	\N	2	2	2024-06-24 10:20:12	2024-06-24 10:20:14	1719195616Pt9t.mp3	\N		1	2024-06-24 10:30:02	2024-06-24 10:30:02	35
3213	\N	\N	2	3	2024-06-24 10:20:15	2024-06-24 10:20:18	1719195618HoU4.mp3	\N		1	2024-06-24 10:30:02	2024-06-24 10:30:02	35
3214	\N	\N	2	4	2024-06-24 10:20:19	2024-06-24 10:20:23	1719195623Qnew.mp3	\N		1	2024-06-24 10:30:02	2024-06-24 10:30:02	35
3215	\N	\N	2	2	2024-06-24 10:20:24	2024-06-24 10:20:26	1719195626bQ0r.mp3	\N		1	2024-06-24 10:30:02	2024-06-24 10:30:02	35
3216	\N	\N	2	1	2024-06-24 10:20:27	2024-06-24 10:20:28	1719195629A1P0.mp3	\N		1	2024-06-24 10:30:02	2024-06-24 10:30:02	35
3217	\N	\N	2	2	2024-06-24 10:20:31	2024-06-24 10:20:33	1719195633D6hK.mp3	\N		1	2024-06-24 10:30:02	2024-06-24 10:30:02	35
3218	\N	\N	2	825	2024-06-24 10:19:02	2024-06-24 10:32:47	171919636814DX.mp3	\N		1	2024-06-24 10:40:03	2024-06-24 10:40:03	35
3219	\N	\N	2	830	2024-06-24 10:20:04	2024-06-24 10:33:54	1719196434wkLU.mp3	\N		1	2024-06-24 10:40:03	2024-06-24 10:40:03	35
3220	\N	\N	2	3	2024-06-24 10:34:24	2024-06-24 10:34:27	1719196467TmhE.mp3	\N		1	2024-06-24 10:40:03	2024-06-24 10:40:03	35
3221	\N	\N	2	1	2024-06-24 10:34:39	2024-06-24 10:34:40	1719196480cnyV.mp3	\N		1	2024-06-24 10:40:03	2024-06-24 10:40:03	35
3222	\N	\N	2	\N	2024-06-24 10:37:15	2024-06-24 10:37:15	1719196636ehOv.mp3	\N		1	2024-06-24 10:40:03	2024-06-24 10:40:03	35
3223	\N	\N	2	3	2024-06-24 10:37:45	2024-06-24 10:37:48	17191966694P9B.mp3	\N		1	2024-06-24 10:40:03	2024-06-24 10:40:03	35
3224	\N	\N	2	2	2024-06-24 10:37:48	2024-06-24 10:37:50	1719196672dUE5.mp3	\N		1	2024-06-24 10:40:03	2024-06-24 10:40:03	35
3225	\N	\N	2	1	2024-06-24 10:37:54	2024-06-24 10:37:55	1719196676sA71.mp3	\N		1	2024-06-24 10:40:03	2024-06-24 10:40:03	35
3226	\N	\N	2	3	2024-06-24 10:37:59	2024-06-24 10:38:02	1719196683Fxpl.mp3	\N		1	2024-06-24 10:40:03	2024-06-24 10:40:03	35
3227	\N	\N	2	2	2024-06-24 10:38:04	2024-06-24 10:38:06	1719196687dTb4.mp3	\N		1	2024-06-24 10:40:03	2024-06-24 10:40:03	35
3228	\N	\N	2	5	2024-06-24 10:38:10	2024-06-24 10:38:15	1719196696zOeX.mp3	\N		1	2024-06-24 10:40:03	2024-06-24 10:40:03	35
3229	\N	\N	2	2	2024-06-24 10:38:15	2024-06-24 10:38:17	1719196697TvjW.mp3	\N		1	2024-06-24 10:40:03	2024-06-24 10:40:03	35
3230	\N	\N	2	3	2024-06-24 10:38:21	2024-06-24 10:38:24	1719196705xZVB.mp3	\N		1	2024-06-24 10:40:03	2024-06-24 10:40:03	35
3231	\N	\N	2	5	2024-06-24 10:38:24	2024-06-24 10:38:29	1719196709vcSF.mp3	\N		1	2024-06-24 10:40:03	2024-06-24 10:40:03	35
3232	\N	\N	2	4	2024-06-24 10:38:29	2024-06-24 10:38:33	1719196713vYdP.mp3	\N		1	2024-06-24 10:40:03	2024-06-24 10:40:03	35
3233	\N	\N	2	3	2024-06-24 10:38:33	2024-06-24 10:38:36	1719196716U3as.mp3	\N		1	2024-06-24 10:40:03	2024-06-24 10:40:03	35
3234	\N	\N	2	1	2024-06-24 10:38:47	2024-06-24 10:38:48	17191967302rcp.mp3	\N		1	2024-06-24 10:40:03	2024-06-24 10:40:03	35
3235	\N	\N	2	3	2024-06-24 10:39:09	2024-06-24 10:39:12	1719196753Xsx8.mp3	\N		1	2024-06-24 10:40:03	2024-06-24 10:40:03	35
3236	\N	\N	2	3	2024-06-24 10:39:12	2024-06-24 10:39:15	1719196756Z36V.mp3	\N		1	2024-06-24 10:40:03	2024-06-24 10:40:03	35
3237	\N	\N	2	2	2024-06-24 10:39:15	2024-06-24 10:39:17	1719196758i8bO.mp3	\N		1	2024-06-24 10:40:03	2024-06-24 10:40:03	35
3238	\N	\N	2	1	2024-06-24 10:39:19	2024-06-24 10:39:20	171919676190hl.mp3	\N		1	2024-06-24 10:40:03	2024-06-24 10:40:03	35
3239	\N	\N	2	4	2024-06-24 10:39:28	2024-06-24 10:39:32	1719196773wG5a.mp3	\N		1	2024-06-24 10:40:03	2024-06-24 10:40:03	35
3240	\N	\N	2	\N	2024-06-24 10:39:32	2024-06-24 10:39:32	1719196773SeQw.mp3	\N		1	2024-06-24 10:40:03	2024-06-24 10:40:03	35
3241	\N	\N	2	1	2024-06-24 10:39:41	2024-06-24 10:39:42	1719196782AySW.mp3	\N		1	2024-06-24 10:40:03	2024-06-24 10:40:03	35
3242	\N	\N	2	\N	2024-06-24 10:40:33	2024-06-24 10:40:33	1719196834q9dz.mp3	\N		1	2024-06-24 10:50:02	2024-06-24 10:50:02	35
3243	\N	\N	2	2	2024-06-24 10:40:34	2024-06-24 10:40:36	1719196836z6jd.mp3	\N		1	2024-06-24 10:50:02	2024-06-24 10:50:02	35
3244	\N	\N	2	2	2024-06-24 10:40:38	2024-06-24 10:40:40	1719196841cuDA.mp3	\N		1	2024-06-24 10:50:02	2024-06-24 10:50:02	35
3245	\N	\N	2	1	2024-06-24 10:40:47	2024-06-24 10:40:48	1719196850zMBI.mp3	\N		1	2024-06-24 10:50:02	2024-06-24 10:50:02	35
3246	\N	\N	2	3	2024-06-24 10:40:49	2024-06-24 10:40:52	1719196852mQn0.mp3	\N		1	2024-06-24 10:50:02	2024-06-24 10:50:02	35
3247	\N	\N	2	451	2024-06-24 10:38:36	2024-06-24 10:46:07	1719197168r0g7.mp3	\N		1	2024-06-24 10:50:02	2024-06-24 10:50:02	35
3248	\N	\N	2	420	2024-06-24 10:40:13	2024-06-24 10:47:13	1719197234LgCf.mp3	\N		1	2024-06-24 10:50:02	2024-06-24 10:50:02	35
3249	\N	\N	2	2	2024-06-24 10:54:31	2024-06-24 10:54:33	1719197674dBJt.mp3	\N		1	2024-06-24 11:00:03	2024-06-24 11:00:03	35
3250	\N	\N	2	3	2024-06-24 10:54:42	2024-06-24 10:54:45	1719197685q77q.mp3	\N		1	2024-06-24 11:00:03	2024-06-24 11:00:03	35
3251	\N	\N	2	2	2024-06-24 10:54:54	2024-06-24 10:54:56	17191976964FfM.mp3	\N		1	2024-06-24 11:00:03	2024-06-24 11:00:03	35
3252	\N	\N	2	2	2024-06-24 10:54:57	2024-06-24 10:54:59	17191977005TXd.mp3	\N		1	2024-06-24 11:00:03	2024-06-24 11:00:03	35
3253	\N	\N	2	2	2024-06-24 10:55:01	2024-06-24 10:55:03	1719197704Yk33.mp3	\N		1	2024-06-24 11:00:03	2024-06-24 11:00:03	35
3254	\N	\N	2	2	2024-06-24 10:55:05	2024-06-24 10:55:07	1719197708NlDO.mp3	\N		1	2024-06-24 11:00:03	2024-06-24 11:00:03	35
3255	\N	\N	2	2	2024-06-24 10:55:10	2024-06-24 10:55:12	1719197713ksCY.mp3	\N		1	2024-06-24 11:00:03	2024-06-24 11:00:03	35
3256	\N	\N	2	2	2024-06-24 10:56:01	2024-06-24 10:56:03	1719197764n0AV.mp3	\N		1	2024-06-24 11:00:03	2024-06-24 11:00:03	35
3257	\N	\N	2	3	2024-06-24 10:56:05	2024-06-24 10:56:08	1719197769JLta.mp3	\N		1	2024-06-24 11:00:03	2024-06-24 11:00:03	35
3258	\N	\N	2	2	2024-06-24 10:56:09	2024-06-24 10:56:11	1719197772FOb6.mp3	\N		1	2024-06-24 11:00:03	2024-06-24 11:00:03	35
3259	\N	\N	2	5	2024-06-24 10:56:13	2024-06-24 10:56:18	171919777983lm.mp3	\N		1	2024-06-24 11:00:03	2024-06-24 11:00:03	35
3260	\N	\N	2	10	2024-06-24 11:03:22	2024-06-24 11:03:32	1719198213SDQY.mp3	\N		1	2024-06-24 11:10:02	2024-06-24 11:10:02	35
3261	\N	\N	2	6	2024-06-24 11:03:45	2024-06-24 11:03:51	1719198232OMKw.mp3	\N		1	2024-06-24 11:10:02	2024-06-24 11:10:02	35
3262	\N	\N	2	5	2024-06-24 11:04:13	2024-06-24 11:04:18	1719198261D2If.mp3	\N		1	2024-06-24 11:10:02	2024-06-24 11:10:02	35
3263	\N	\N	2	1	2024-06-24 11:04:20	2024-06-24 11:04:21	1719198262AOCW.mp3	\N		1	2024-06-24 11:10:02	2024-06-24 11:10:02	35
3264	\N	\N	2	5	2024-06-24 11:04:24	2024-06-24 11:04:29	1719198270dFOH.mp3	\N		1	2024-06-24 11:10:02	2024-06-24 11:10:02	35
3265	\N	\N	2	2	2024-06-24 11:04:53	2024-06-24 11:04:55	1719198295buCE.mp3	\N		1	2024-06-24 11:10:02	2024-06-24 11:10:02	35
3266	\N	\N	2	3	2024-06-24 11:04:58	2024-06-24 11:05:01	1719198302ZgV3.mp3	\N		1	2024-06-24 11:10:02	2024-06-24 11:10:02	35
3267	\N	\N	2	2	2024-06-24 11:05:07	2024-06-24 11:05:09	1719198310C3vu.mp3	\N		1	2024-06-24 11:10:02	2024-06-24 11:10:02	35
3268	\N	\N	2	\N	2024-06-24 11:05:25	2024-06-24 11:05:25	1719198327cO8r.mp3	\N		1	2024-06-24 11:10:02	2024-06-24 11:10:02	35
3269	\N	\N	2	2	2024-06-24 11:06:02	2024-06-24 11:06:04	1719198364BJSd.mp3	\N		1	2024-06-24 11:10:02	2024-06-24 11:10:02	35
3270	\N	\N	2	2	2024-06-24 11:10:02	2024-06-24 11:10:04	1719198605L8ZF.mp3	\N		1	2024-06-24 11:20:03	2024-06-24 11:20:03	35
3271	\N	\N	2	3	2024-06-24 11:10:14	2024-06-24 11:10:17	1719198617rT7t.mp3	\N		1	2024-06-24 11:20:03	2024-06-24 11:20:03	35
3272	\N	\N	2	2	2024-06-24 11:10:24	2024-06-24 11:10:26	1719198627nDeW.mp3	\N		1	2024-06-24 11:20:03	2024-06-24 11:20:03	35
3273	\N	\N	2	3	2024-06-24 11:10:38	2024-06-24 11:10:41	1719198642Zp46.mp3	\N		1	2024-06-24 11:20:03	2024-06-24 11:20:03	35
3274	\N	\N	2	3	2024-06-24 11:10:42	2024-06-24 11:10:45	1719198645xEcC.mp3	\N		1	2024-06-24 11:20:03	2024-06-24 11:20:03	35
3275	\N	\N	2	2	2024-06-24 11:10:46	2024-06-24 11:10:48	1719198649Lgdr.mp3	\N		1	2024-06-24 11:20:03	2024-06-24 11:20:03	35
3276	\N	\N	2	2	2024-06-24 11:10:50	2024-06-24 11:10:52	1719198653gC9h.mp3	\N		1	2024-06-24 11:20:03	2024-06-24 11:20:03	35
3277	\N	\N	2	3	2024-06-24 11:10:53	2024-06-24 11:10:56	1719198657y7cu.mp3	\N		1	2024-06-24 11:20:03	2024-06-24 11:20:03	35
3278	\N	\N	2	2	2024-06-24 11:10:58	2024-06-24 11:11:00	1719198661FKIg.mp3	\N		1	2024-06-24 11:20:03	2024-06-24 11:20:03	35
3279	\N	\N	2	3	2024-06-24 11:11:02	2024-06-24 11:11:05	1719198666nqUc.mp3	\N		1	2024-06-24 11:20:03	2024-06-24 11:20:03	35
3280	\N	\N	2	1	2024-06-24 11:15:56	2024-06-24 11:15:57	1719198957agFt.mp3	\N		1	2024-06-24 11:20:03	2024-06-24 11:20:03	35
3281	\N	\N	2	2	2024-06-24 11:16:00	2024-06-24 11:16:02	17191989628OI9.mp3	\N		1	2024-06-24 11:20:03	2024-06-24 11:20:03	35
3282	\N	\N	2	\N	2024-06-24 11:16:55	2024-06-24 11:16:55	1719199016fTCi.mp3	\N		1	2024-06-24 11:20:03	2024-06-24 11:20:03	35
3283	\N	\N	2	2	2024-06-24 11:16:57	2024-06-24 11:16:59	1719199020mPFg.mp3	\N		1	2024-06-24 11:20:03	2024-06-24 11:20:03	35
3284	\N	\N	2	2	2024-06-24 11:17:25	2024-06-24 11:17:27	1719199048qIdB.mp3	\N		1	2024-06-24 11:20:03	2024-06-24 11:20:03	35
3285	\N	\N	2	1	2024-06-24 11:17:28	2024-06-24 11:17:29	1719199050wlYs.mp3	\N		1	2024-06-24 11:20:03	2024-06-24 11:20:03	35
3286	\N	\N	2	2	2024-06-24 11:17:30	2024-06-24 11:17:32	1719199052d9Zg.mp3	\N		1	2024-06-24 11:20:03	2024-06-24 11:20:03	35
3287	\N	\N	2	1	2024-06-24 11:17:49	2024-06-24 11:17:50	1719199071mZEs.mp3	\N		1	2024-06-24 11:20:03	2024-06-24 11:20:03	35
3288	\N	\N	2	2	2024-06-24 11:17:52	2024-06-24 11:17:54	1719199074bjEg.mp3	\N		1	2024-06-24 11:20:03	2024-06-24 11:20:03	35
3289	\N	\N	2	2	2024-06-24 11:17:55	2024-06-24 11:17:57	1719199078SiX4.mp3	\N		1	2024-06-24 11:20:03	2024-06-24 11:20:03	35
3290	\N	\N	2	2	2024-06-24 11:17:58	2024-06-24 11:18:00	1719199080t9zW.mp3	\N		1	2024-06-24 11:20:03	2024-06-24 11:20:03	35
3291	\N	\N	2	2	2024-06-24 11:18:03	2024-06-24 11:18:05	1719199085hZmX.mp3	\N		1	2024-06-24 11:20:03	2024-06-24 11:20:03	35
3292	\N	\N	2	2	2024-06-24 11:18:05	2024-06-24 11:18:07	1719199088zJvE.mp3	\N		1	2024-06-24 11:20:03	2024-06-24 11:20:03	35
3293	\N	\N	2	2	2024-06-24 11:18:14	2024-06-24 11:18:16	17191990963t5f.mp3	\N		1	2024-06-24 11:20:03	2024-06-24 11:20:03	35
3294	\N	\N	2	2	2024-06-24 11:18:23	2024-06-24 11:18:25	1719199105vSHT.mp3	\N		1	2024-06-24 11:20:03	2024-06-24 11:20:03	35
3295	\N	\N	2	2	2024-06-24 11:18:28	2024-06-24 11:18:30	1719199111MY3q.mp3	\N		1	2024-06-24 11:20:03	2024-06-24 11:20:03	35
3296	\N	\N	2	2	2024-06-24 11:18:31	2024-06-24 11:18:33	1719199113d3ZJ.mp3	\N		1	2024-06-24 11:20:03	2024-06-24 11:20:03	35
3297	\N	\N	2	10	2024-06-24 11:18:46	2024-06-24 11:18:56	1719199155MCTg.mp3	\N		1	2024-06-24 11:20:03	2024-06-24 11:20:03	35
3298	\N	\N	2	\N	2024-06-24 11:19:14	2024-06-24 11:19:14	1719199155AqR1.mp3	\N		1	2024-06-24 11:20:03	2024-06-24 11:20:03	35
3299	\N	\N	2	2	2024-06-24 11:19:15	2024-06-24 11:19:17	1719199157qOa3.mp3	\N		1	2024-06-24 11:20:03	2024-06-24 11:20:03	35
3300	\N	\N	2	\N	2024-06-24 11:19:17	2024-06-24 11:19:17	17191991582Dvr.mp3	\N		1	2024-06-24 11:20:03	2024-06-24 11:20:03	35
3301	\N	\N	2	1	2024-06-24 11:19:27	2024-06-24 11:19:28	1719199169GXci.mp3	\N		1	2024-06-24 11:20:03	2024-06-24 11:20:03	35
3302	\N	\N	2	2	2024-06-24 11:19:29	2024-06-24 11:19:31	17191991726Kr8.mp3	\N		1	2024-06-24 11:20:03	2024-06-24 11:20:03	35
3303	\N	\N	2	869	2024-06-24 11:10:05	2024-06-24 11:24:34	1719199474jufP.mp3	\N		1	2024-06-24 11:30:02	2024-06-24 11:30:02	35
3304	\N	\N	2	2	2024-06-24 11:26:31	2024-06-24 11:26:33	17191995937KXz.mp3	\N		1	2024-06-24 11:30:02	2024-06-24 11:30:02	35
3305	\N	\N	2	2	2024-06-24 11:26:35	2024-06-24 11:26:37	1719199597aiGe.mp3	\N		1	2024-06-24 11:30:02	2024-06-24 11:30:02	35
3306	\N	\N	2	2	2024-06-24 11:26:39	2024-06-24 11:26:41	1719199602cTL8.mp3	\N		1	2024-06-24 11:30:02	2024-06-24 11:30:02	35
3307	\N	\N	2	2	2024-06-24 11:26:42	2024-06-24 11:26:44	1719199604hRCt.mp3	\N		1	2024-06-24 11:30:02	2024-06-24 11:30:02	35
3308	\N	\N	2	2	2024-06-24 11:26:45	2024-06-24 11:26:47	1719199608XzH9.mp3	\N		1	2024-06-24 11:30:02	2024-06-24 11:30:02	35
3309	\N	\N	2	2	2024-06-24 11:26:48	2024-06-24 11:26:50	1719199611wxr3.mp3	\N		1	2024-06-24 11:30:02	2024-06-24 11:30:02	35
3310	\N	\N	2	2	2024-06-24 11:26:51	2024-06-24 11:26:53	1719199614nV0X.mp3	\N		1	2024-06-24 11:30:02	2024-06-24 11:30:02	35
3311	\N	\N	2	2	2024-06-24 11:26:55	2024-06-24 11:26:57	1719199618EN5Y.mp3	\N		1	2024-06-24 11:30:02	2024-06-24 11:30:02	35
3312	\N	\N	2	2	2024-06-24 11:26:58	2024-06-24 11:27:00	1719199621Vapm.mp3	\N		1	2024-06-24 11:30:02	2024-06-24 11:30:02	35
3313	\N	\N	2	1	2024-06-24 11:27:04	2024-06-24 11:27:05	1719199626PeiL.mp3	\N		1	2024-06-24 11:30:02	2024-06-24 11:30:02	35
3314	\N	\N	2	\N	2024-06-24 11:27:05	2024-06-24 11:27:05	1719199626sI9F.mp3	\N		1	2024-06-24 11:30:02	2024-06-24 11:30:02	35
3315	\N	\N	2	1	2024-06-24 11:27:07	2024-06-24 11:27:08	1719199628bth8.mp3	\N		1	2024-06-24 11:30:02	2024-06-24 11:30:02	35
3316	\N	\N	2	\N	2024-06-24 11:27:10	2024-06-24 11:27:10	1719199630hKT3.mp3	\N		1	2024-06-24 11:30:02	2024-06-24 11:30:02	35
3317	\N	\N	2	2	2024-06-24 11:27:11	2024-06-24 11:27:13	1719199634hwZu.mp3	\N		1	2024-06-24 11:30:02	2024-06-24 11:30:02	35
3318	\N	\N	2	2	2024-06-24 11:27:15	2024-06-24 11:27:17	1719199637fUAC.mp3	\N		1	2024-06-24 11:30:02	2024-06-24 11:30:02	35
3319	\N	\N	2	2	2024-06-24 11:27:18	2024-06-24 11:27:20	1719199641Her5.mp3	\N		1	2024-06-24 11:30:02	2024-06-24 11:30:02	35
3320	\N	\N	2	2	2024-06-24 11:27:21	2024-06-24 11:27:23	1719199644paHO.mp3	\N		1	2024-06-24 11:30:02	2024-06-24 11:30:02	35
3321	\N	\N	2	2	2024-06-24 11:27:24	2024-06-24 11:27:26	17191996461Hgo.mp3	\N		1	2024-06-24 11:30:02	2024-06-24 11:30:02	35
3322	\N	\N	2	\N	2024-06-26 09:07:04	2024-06-26 09:07:04	1719364025clmz.mp3	\N		1	2024-06-26 09:10:02	2024-06-26 09:10:02	35
3323	\N	\N	2	2	2024-06-26 09:07:10	2024-06-26 09:07:12	17193640323xU2.mp3	\N		1	2024-06-26 09:10:02	2024-06-26 09:10:02	35
3324	\N	\N	2	2	2024-06-26 09:07:18	2024-06-26 09:07:20	1719364041H8As.mp3	\N		1	2024-06-26 09:10:02	2024-06-26 09:10:02	35
3325	\N	\N	2	3	2024-06-26 09:07:29	2024-06-26 09:07:32	1719364053petL.mp3	\N		1	2024-06-26 09:10:02	2024-06-26 09:10:02	35
3326	\N	\N	2	3	2024-06-26 09:07:43	2024-06-26 09:07:46	1719364067mBUU.mp3	\N		1	2024-06-26 09:10:02	2024-06-26 09:10:02	35
3327	\N	\N	2	1	2024-06-26 09:07:48	2024-06-26 09:07:49	1719364070i5e8.mp3	\N		1	2024-06-26 09:10:02	2024-06-26 09:10:02	35
3328	\N	\N	2	2	2024-06-26 09:07:51	2024-06-26 09:07:53	1719364073dxKd.mp3	\N		1	2024-06-26 09:10:02	2024-06-26 09:10:02	35
3329	\N	\N	2	1	2024-06-26 09:07:54	2024-06-26 09:07:55	17193640765Yt7.mp3	\N		1	2024-06-26 09:10:02	2024-06-26 09:10:02	35
3330	\N	\N	2	2	2024-06-26 09:08:00	2024-06-26 09:08:02	1719364083BgBD.mp3	\N		1	2024-06-26 09:10:02	2024-06-26 09:10:02	35
3331	\N	\N	2	2	2024-06-26 09:08:03	2024-06-26 09:08:05	1719364087jh6c.mp3	\N		1	2024-06-26 09:10:02	2024-06-26 09:10:02	35
3332	\N	\N	2	1	2024-06-26 09:08:07	2024-06-26 09:08:08	1719364089UFAn.mp3	\N		1	2024-06-26 09:10:02	2024-06-26 09:10:02	35
3333	\N	\N	2	1	2024-06-26 09:08:14	2024-06-26 09:08:15	1719364095LC82.mp3	\N		1	2024-06-26 09:10:02	2024-06-26 09:10:02	35
3334	\N	\N	2	\N	2024-06-26 09:08:15	2024-06-26 09:08:15	1719364095r3Hx.mp3	\N		1	2024-06-26 09:10:02	2024-06-26 09:10:02	35
3335	\N	\N	2	\N	2024-06-26 09:08:17	2024-06-26 09:08:17	1719364098fYcp.mp3	\N		1	2024-06-26 09:10:02	2024-06-26 09:10:02	35
3336	\N	\N	2	\N	2024-06-26 09:08:17	2024-06-26 09:08:17	1719364098LO1V.mp3	\N		1	2024-06-26 09:10:02	2024-06-26 09:10:02	35
3337	\N	\N	2	\N	2024-06-26 09:08:19	2024-06-26 09:08:19	1719364099tM5i.mp3	\N		1	2024-06-26 09:10:02	2024-06-26 09:10:02	35
3338	\N	\N	2	\N	2024-06-26 09:08:19	2024-06-26 09:08:19	1719364099iB14.mp3	\N		1	2024-06-26 09:10:02	2024-06-26 09:10:02	35
3339	\N	\N	2	\N	2024-06-26 09:08:21	2024-06-26 09:08:21	1719364102gy9r.mp3	\N		1	2024-06-26 09:10:02	2024-06-26 09:10:02	35
3340	\N	\N	2	\N	2024-06-26 09:08:21	2024-06-26 09:08:21	1719364102GWxa.mp3	\N		1	2024-06-26 09:10:02	2024-06-26 09:10:02	35
3341	\N	\N	2	\N	2024-06-26 09:08:27	2024-06-26 09:08:27	1719364107rxQL.mp3	\N		1	2024-06-26 09:10:02	2024-06-26 09:10:02	35
3342	\N	\N	2	2	2024-06-26 09:08:28	2024-06-26 09:08:30	1719364111ds5f.mp3	\N		1	2024-06-26 09:10:02	2024-06-26 09:10:02	35
3343	\N	\N	2	3	2024-06-26 09:08:31	2024-06-26 09:08:34	1719364115jXv0.mp3	\N		1	2024-06-26 09:10:02	2024-06-26 09:10:02	35
3344	\N	\N	2	4	2024-06-26 09:08:35	2024-06-26 09:08:39	1719364119kWlt.mp3	\N		1	2024-06-26 09:10:02	2024-06-26 09:10:02	35
3345	\N	\N	2	2	2024-06-26 09:08:42	2024-06-26 09:08:44	1719364125f3m7.mp3	\N		1	2024-06-26 09:10:02	2024-06-26 09:10:02	35
3346	\N	\N	2	2	2024-06-26 09:08:45	2024-06-26 09:08:47	17193641288Psw.mp3	\N		1	2024-06-26 09:10:02	2024-06-26 09:10:02	35
3347	\N	\N	2	3	2024-06-26 09:08:49	2024-06-26 09:08:52	1719364133qC8e.mp3	\N		1	2024-06-26 09:10:02	2024-06-26 09:10:02	35
3348	\N	\N	2	4	2024-06-26 09:08:55	2024-06-26 09:08:59	1719364139FMFU.mp3	\N		1	2024-06-26 09:10:02	2024-06-26 09:10:02	35
3349	\N	\N	2	1	2024-06-26 09:09:00	2024-06-26 09:09:01	17193641421hCE.mp3	\N		1	2024-06-26 09:10:02	2024-06-26 09:10:02	35
3350	\N	\N	2	2	2024-06-26 09:09:03	2024-06-26 09:09:05	1719364147utM5.mp3	\N		1	2024-06-26 09:10:02	2024-06-26 09:10:02	35
3351	\N	\N	2	2	2024-06-26 09:09:07	2024-06-26 09:09:09	1719364149hvIu.mp3	\N		1	2024-06-26 09:10:02	2024-06-26 09:10:02	35
3352	\N	\N	2	3	2024-06-26 09:09:10	2024-06-26 09:09:13	1719364153Zghj.mp3	\N		1	2024-06-26 09:10:02	2024-06-26 09:10:02	35
3353	\N	\N	2	2	2024-06-26 09:09:14	2024-06-26 09:09:16	17193641565LGg.mp3	\N		1	2024-06-26 09:10:02	2024-06-26 09:10:02	35
3354	\N	\N	2	3	2024-06-26 09:09:19	2024-06-26 09:09:22	1719364163T9LP.mp3	\N		1	2024-06-26 09:10:02	2024-06-26 09:10:02	35
3355	\N	\N	2	2	2024-06-26 09:09:23	2024-06-26 09:09:25	1719364166PVNv.mp3	\N		1	2024-06-26 09:10:02	2024-06-26 09:10:02	35
3356	\N	\N	2	1	2024-06-26 09:09:28	2024-06-26 09:09:29	1719364170qUbC.mp3	\N		1	2024-06-26 09:10:02	2024-06-26 09:10:02	35
3357	\N	\N	2	\N	2024-06-26 09:09:35	2024-06-26 09:09:35	1719364175jxh0.mp3	\N		1	2024-06-26 09:10:02	2024-06-26 09:10:02	35
3358	\N	\N	2	2	2024-06-26 09:09:36	2024-06-26 09:09:38	17193641789n6y.mp3	\N		1	2024-06-26 09:10:02	2024-06-26 09:10:02	35
3359	\N	\N	2	1	2024-06-26 09:09:39	2024-06-26 09:09:40	1719364180ACQ4.mp3	\N		1	2024-06-26 09:10:02	2024-06-26 09:10:02	35
3360	\N	\N	2	1	2024-06-26 09:09:43	2024-06-26 09:09:44	1719364185N9RH.mp3	\N		1	2024-06-26 09:10:02	2024-06-26 09:10:02	35
3361	\N	\N	2	\N	2024-06-26 09:09:44	2024-06-26 09:09:44	1719364185P0um.mp3	\N		1	2024-06-26 09:10:02	2024-06-26 09:10:02	35
3362	\N	\N	2	1	2024-06-26 09:09:46	2024-06-26 09:09:47	1719364187pbnY.mp3	\N		1	2024-06-26 09:10:02	2024-06-26 09:10:02	35
3363	\N	\N	2	\N	2024-06-26 09:09:47	2024-06-26 09:09:47	1719364187E1hB.mp3	\N		1	2024-06-26 09:10:02	2024-06-26 09:10:02	35
3364	\N	\N	2	\N	2024-06-26 09:09:48	2024-06-26 09:09:48	1719364189YmRb.mp3	\N		1	2024-06-26 09:10:02	2024-06-26 09:10:02	35
3365	\N	\N	2	1	2024-06-26 09:09:48	2024-06-26 09:09:49	1719364190GLUh.mp3	\N		1	2024-06-26 09:10:02	2024-06-26 09:10:02	35
3366	\N	\N	2	\N	2024-06-26 09:09:50	2024-06-26 09:09:50	1719364191ud2p.mp3	\N		1	2024-06-26 09:10:02	2024-06-26 09:10:02	35
3367	\N	\N	2	\N	2024-06-26 09:09:50	2024-06-26 09:09:50	1719364191IEDy.mp3	\N		1	2024-06-26 09:10:02	2024-06-26 09:10:02	35
3368	\N	\N	2	\N	2024-06-26 09:09:52	2024-06-26 09:09:52	1719364192hnxW.mp3	\N		1	2024-06-26 09:10:02	2024-06-26 09:10:02	35
3369	\N	\N	2	\N	2024-06-26 09:09:52	2024-06-26 09:09:52	17193641937Xmz.mp3	\N		1	2024-06-26 09:10:02	2024-06-26 09:10:02	35
3370	\N	\N	2	\N	2024-06-26 09:10:03	2024-06-26 09:10:03	1719364204yt6r.mp3	\N		1	2024-06-26 09:20:03	2024-06-26 09:20:03	35
3371	\N	\N	2	2	2024-06-26 09:10:11	2024-06-26 09:10:13	1719364214S1bz.mp3	\N		1	2024-06-26 09:20:03	2024-06-26 09:20:03	35
3372	\N	\N	2	2	2024-06-26 09:10:14	2024-06-26 09:10:16	1719364217W7dh.mp3	\N		1	2024-06-26 09:20:03	2024-06-26 09:20:03	35
3373	\N	\N	2	1	2024-06-26 09:10:18	2024-06-26 09:10:19	1719364220zZXb.mp3	\N		1	2024-06-26 09:20:03	2024-06-26 09:20:03	35
3374	\N	\N	2	\N	2024-06-26 09:10:21	2024-06-26 09:10:21	1719364222TqgK.mp3	\N		1	2024-06-26 09:20:03	2024-06-26 09:20:03	35
3375	\N	\N	2	2	2024-06-26 09:10:23	2024-06-26 09:10:25	1719364226VHib.mp3	\N		1	2024-06-26 09:20:03	2024-06-26 09:20:03	35
3376	\N	\N	2	1	2024-06-26 09:10:26	2024-06-26 09:10:27	1719364228CiOi.mp3	\N		1	2024-06-26 09:20:03	2024-06-26 09:20:03	35
3377	\N	\N	2	2	2024-06-26 09:10:30	2024-06-26 09:10:32	1719364233LeLu.mp3	\N		1	2024-06-26 09:20:03	2024-06-26 09:20:03	35
3378	\N	\N	2	4	2024-06-26 09:10:35	2024-06-26 09:10:39	1719364240PHbI.mp3	\N		1	2024-06-26 09:20:03	2024-06-26 09:20:03	35
3379	\N	\N	2	1	2024-06-26 09:10:48	2024-06-26 09:10:49	1719364250JrTo.mp3	\N		1	2024-06-26 09:20:03	2024-06-26 09:20:03	35
3380	\N	\N	2	166279	2024-06-24 11:06:40	2024-06-26 09:17:59	1719364679dGjf.mp3	\N		1	2024-06-26 09:20:03	2024-06-26 09:20:03	35
3381	\N	\N	2	2	2024-06-26 09:21:49	2024-06-26 09:21:51	1719364912udkC.mp3	\N		1	2024-06-26 09:30:03	2024-06-26 09:30:03	35
3382	\N	\N	2	1	2024-06-26 09:21:53	2024-06-26 09:21:54	1719364914tUMe.mp3	\N		1	2024-06-26 09:30:03	2024-06-26 09:30:03	35
3383	\N	\N	2	2	2024-06-26 09:21:56	2024-06-26 09:21:58	1719364919KXjg.mp3	\N		1	2024-06-26 09:30:03	2024-06-26 09:30:03	35
3384	\N	\N	2	1	2024-06-26 09:22:00	2024-06-26 09:22:01	17193649229v2e.mp3	\N		1	2024-06-26 09:30:03	2024-06-26 09:30:03	35
3385	\N	\N	2	3	2024-06-26 09:22:02	2024-06-26 09:22:05	1719364926PZPE.mp3	\N		1	2024-06-26 09:30:03	2024-06-26 09:30:03	35
3386	\N	\N	2	1	2024-06-26 09:22:09	2024-06-26 09:22:10	1719364931T3Dq.mp3	\N		1	2024-06-26 09:30:03	2024-06-26 09:30:03	35
3387	\N	\N	2	1	2024-06-26 09:22:12	2024-06-26 09:22:13	1719364934NcGp.mp3	\N		1	2024-06-26 09:30:03	2024-06-26 09:30:03	35
3388	\N	\N	2	2	2024-06-26 09:22:14	2024-06-26 09:22:16	1719364936EniU.mp3	\N		1	2024-06-26 09:30:03	2024-06-26 09:30:03	35
3389	\N	\N	2	4	2024-06-26 09:22:19	2024-06-26 09:22:23	1719364944LCuH.mp3	\N		1	2024-06-26 09:30:03	2024-06-26 09:30:03	35
3390	\N	\N	2	2	2024-06-26 09:22:24	2024-06-26 09:22:26	1719364947sBdJ.mp3	\N		1	2024-06-26 09:30:03	2024-06-26 09:30:03	35
3391	\N	\N	2	1	2024-06-26 09:22:27	2024-06-26 09:22:28	1719364948ZX30.mp3	\N		1	2024-06-26 09:30:03	2024-06-26 09:30:03	35
3392	\N	\N	2	4	2024-06-26 09:22:29	2024-06-26 09:22:33	17193649538Dhp.mp3	\N		1	2024-06-26 09:30:03	2024-06-26 09:30:03	35
3393	\N	\N	2	3	2024-06-26 09:22:34	2024-06-26 09:22:37	1719364957IGhG.mp3	\N		1	2024-06-26 09:30:03	2024-06-26 09:30:03	35
3394	\N	\N	2	1	2024-06-26 09:22:38	2024-06-26 09:22:39	1719364960iowz.mp3	\N		1	2024-06-26 09:30:03	2024-06-26 09:30:03	35
3395	\N	\N	2	2	2024-06-26 09:22:40	2024-06-26 09:22:42	1719364962Jol2.mp3	\N		1	2024-06-26 09:30:03	2024-06-26 09:30:03	35
3396	\N	\N	2	2	2024-06-26 09:22:43	2024-06-26 09:22:45	1719364966b763.mp3	\N		1	2024-06-26 09:30:03	2024-06-26 09:30:03	35
3397	\N	\N	2	2	2024-06-26 09:22:46	2024-06-26 09:22:48	1719364969Pyqn.mp3	\N		1	2024-06-26 09:30:03	2024-06-26 09:30:03	35
3398	\N	\N	2	1	2024-06-26 09:22:50	2024-06-26 09:22:51	1719364972m3bW.mp3	\N		1	2024-06-26 09:30:03	2024-06-26 09:30:03	35
3399	\N	\N	2	\N	2024-06-26 09:22:54	2024-06-26 09:22:54	1719364975rSvJ.mp3	\N		1	2024-06-26 09:30:03	2024-06-26 09:30:03	35
3400	\N	\N	2	\N	2024-06-26 09:22:54	2024-06-26 09:22:54	1719364975cfnP.mp3	\N		1	2024-06-26 09:30:03	2024-06-26 09:30:03	35
3401	\N	\N	2	\N	2024-06-26 09:22:56	2024-06-26 09:22:56	1719364977kzvJ.mp3	\N		1	2024-06-26 09:30:03	2024-06-26 09:30:03	35
3402	\N	\N	2	\N	2024-06-26 09:22:57	2024-06-26 09:22:57	1719364977103z.mp3	\N		1	2024-06-26 09:30:03	2024-06-26 09:30:03	35
3403	\N	\N	2	1	2024-06-26 09:23:01	2024-06-26 09:23:02	1719364983qWJ8.mp3	\N		1	2024-06-26 09:30:03	2024-06-26 09:30:03	35
3404	\N	\N	2	2	2024-06-26 09:23:03	2024-06-26 09:23:05	1719364985X39J.mp3	\N		1	2024-06-26 09:30:03	2024-06-26 09:30:03	35
3405	\N	\N	2	1	2024-06-26 09:23:06	2024-06-26 09:23:07	1719364988pWbw.mp3	\N		1	2024-06-26 09:30:03	2024-06-26 09:30:03	35
3406	\N	\N	2	3	2024-06-26 09:23:09	2024-06-26 09:23:12	1719364994L4Wm.mp3	\N		1	2024-06-26 09:30:03	2024-06-26 09:30:03	35
3407	\N	\N	2	2	2024-06-26 09:23:13	2024-06-26 09:23:15	1719364995jf3i.mp3	\N		1	2024-06-26 09:30:03	2024-06-26 09:30:03	35
3408	\N	\N	2	2	2024-06-26 09:39:09	2024-06-26 09:39:11	1719365952wLvN.mp3	\N		1	2024-06-26 09:40:02	2024-06-26 09:40:02	35
3409	\N	\N	2	1	2024-06-26 09:39:13	2024-06-26 09:39:14	1719365954vAyb.mp3	\N		1	2024-06-26 09:40:02	2024-06-26 09:40:02	35
3410	\N	\N	2	3	2024-06-26 09:39:14	2024-06-26 09:39:17	1719365957yIad.mp3	\N		1	2024-06-26 09:40:02	2024-06-26 09:40:02	35
3411	\N	\N	2	2	2024-06-26 09:39:18	2024-06-26 09:39:20	1719365961S3tB.mp3	\N		1	2024-06-26 09:40:02	2024-06-26 09:40:02	35
3412	\N	\N	2	1	2024-06-26 09:39:22	2024-06-26 09:39:23	1719365964Va6h.mp3	\N		1	2024-06-26 09:40:02	2024-06-26 09:40:02	35
3413	\N	\N	2	2	2024-06-26 09:39:26	2024-06-26 09:39:28	1719365969AaVe.mp3	\N		1	2024-06-26 09:40:02	2024-06-26 09:40:02	35
3414	\N	\N	2	3	2024-06-26 09:39:30	2024-06-26 09:39:33	1719365973DLr7.mp3	\N		1	2024-06-26 09:40:02	2024-06-26 09:40:02	35
3415	\N	\N	2	1	2024-06-26 09:39:40	2024-06-26 09:39:41	1719365982ZPqq.mp3	\N		1	2024-06-26 09:40:02	2024-06-26 09:40:02	35
3416	\N	\N	2	2	2024-06-26 09:39:42	2024-06-26 09:39:44	1719365984hlHL.mp3	\N		1	2024-06-26 09:40:02	2024-06-26 09:40:02	35
3417	\N	\N	2	1	2024-06-26 09:39:49	2024-06-26 09:39:50	1719365990aslq.mp3	\N		1	2024-06-26 09:40:02	2024-06-26 09:40:02	35
3418	\N	\N	2	2	2024-06-26 09:39:51	2024-06-26 09:39:53	17193659944vud.mp3	\N		1	2024-06-26 09:40:02	2024-06-26 09:40:02	35
3419	\N	\N	2	3	2024-06-26 09:39:55	2024-06-26 09:39:58	17193659988jja.mp3	\N		1	2024-06-26 09:40:02	2024-06-26 09:40:02	35
3420	\N	\N	2	1	2024-06-26 09:40:00	2024-06-26 09:40:01	1719366002cbFP.mp3	\N		1	2024-06-26 09:40:02	2024-06-26 09:40:02	35
3421	\N	\N	2	\N	2024-06-26 09:40:05	2024-06-26 09:40:05	1719366006mJsJ.mp3	\N		1	2024-06-26 09:50:02	2024-06-26 09:50:02	35
3422	\N	\N	2	\N	2024-06-26 09:40:05	2024-06-26 09:40:05	1719366006whVl.mp3	\N		1	2024-06-26 09:50:02	2024-06-26 09:50:02	35
3423	\N	\N	2	\N	2024-06-26 09:40:07	2024-06-26 09:40:07	1719366007v0lh.mp3	\N		1	2024-06-26 09:50:02	2024-06-26 09:50:02	35
3424	\N	\N	2	\N	2024-06-26 09:40:07	2024-06-26 09:40:07	1719366007LpMG.mp3	\N		1	2024-06-26 09:50:02	2024-06-26 09:50:02	35
3425	\N	\N	2	2	2024-06-26 09:40:10	2024-06-26 09:40:12	1719366013IJJq.mp3	\N		1	2024-06-26 09:50:02	2024-06-26 09:50:02	35
3426	\N	\N	2	3	2024-06-26 09:40:13	2024-06-26 09:40:16	1719366018qhyF.mp3	\N		1	2024-06-26 09:50:02	2024-06-26 09:50:02	35
3427	\N	\N	2	\N	2024-06-26 09:40:17	2024-06-26 09:40:17	1719366018NyjB.mp3	\N		1	2024-06-26 09:50:02	2024-06-26 09:50:02	35
3428	\N	\N	2	4	2024-06-26 09:40:18	2024-06-26 09:40:22	1719366023RD4L.mp3	\N		1	2024-06-26 09:50:02	2024-06-26 09:50:02	35
3429	\N	\N	2	3	2024-06-26 09:40:23	2024-06-26 09:40:26	1719366027YHeY.mp3	\N		1	2024-06-26 09:50:02	2024-06-26 09:50:02	35
3430	\N	\N	2	3	2024-06-26 09:43:07	2024-06-26 09:43:10	1719366191DCvS.mp3	\N		1	2024-06-26 09:50:02	2024-06-26 09:50:02	35
3431	\N	\N	2	2	2024-06-26 09:43:19	2024-06-26 09:43:21	1719366202Ynti.mp3	\N		1	2024-06-26 09:50:02	2024-06-26 09:50:02	35
3432	\N	\N	2	2	2024-06-26 09:43:23	2024-06-26 09:43:25	1719366205RehE.mp3	\N		1	2024-06-26 09:50:02	2024-06-26 09:50:02	35
3433	\N	\N	2	1	2024-06-26 09:43:26	2024-06-26 09:43:27	1719366208jKTm.mp3	\N		1	2024-06-26 09:50:02	2024-06-26 09:50:02	35
3434	\N	\N	2	5	2024-06-26 09:43:31	2024-06-26 09:43:36	1719366216EphJ.mp3	\N		1	2024-06-26 09:50:02	2024-06-26 09:50:02	35
3435	\N	\N	2	2	2024-06-26 09:43:36	2024-06-26 09:43:38	1719366219TIdQ.mp3	\N		1	2024-06-26 09:50:02	2024-06-26 09:50:02	35
3436	\N	\N	2	5	2024-06-26 09:43:42	2024-06-26 09:43:47	1719366228CHtK.mp3	\N		1	2024-06-26 09:50:02	2024-06-26 09:50:02	35
3437	\N	\N	2	2	2024-06-26 09:43:58	2024-06-26 09:44:00	1719366241ErHT.mp3	\N		1	2024-06-26 09:50:02	2024-06-26 09:50:02	35
3438	\N	\N	2	1	2024-06-26 09:44:02	2024-06-26 09:44:03	1719366244Mgz0.mp3	\N		1	2024-06-26 09:50:02	2024-06-26 09:50:02	35
3439	\N	\N	2	1	2024-06-26 09:44:17	2024-06-26 09:44:18	1719366259DcH8.mp3	\N		1	2024-06-26 09:50:02	2024-06-26 09:50:02	35
3440	\N	\N	2	\N	2024-06-26 09:44:18	2024-06-26 09:44:18	1719366259kmgH.mp3	\N		1	2024-06-26 09:50:02	2024-06-26 09:50:02	35
3441	\N	\N	2	\N	2024-06-26 09:44:21	2024-06-26 09:44:21	1719366261rTYP.mp3	\N		1	2024-06-26 09:50:02	2024-06-26 09:50:02	35
3442	\N	\N	2	\N	2024-06-26 09:44:21	2024-06-26 09:44:21	1719366261fcwL.mp3	\N		1	2024-06-26 09:50:02	2024-06-26 09:50:02	35
3443	\N	\N	2	1	2024-06-26 09:44:23	2024-06-26 09:44:24	1719366264AB8B.mp3	\N		1	2024-06-26 09:50:02	2024-06-26 09:50:02	35
3444	\N	\N	2	\N	2024-06-26 09:44:24	2024-06-26 09:44:24	17193662653B3n.mp3	\N		1	2024-06-26 09:50:02	2024-06-26 09:50:02	35
3445	\N	\N	2	1	2024-06-26 09:44:27	2024-06-26 09:44:28	17193662688TTR.mp3	\N		1	2024-06-26 09:50:02	2024-06-26 09:50:02	35
3446	\N	\N	2	\N	2024-06-26 09:44:29	2024-06-26 09:44:29	1719366270vtRc.mp3	\N		1	2024-06-26 09:50:02	2024-06-26 09:50:02	35
3447	\N	\N	2	1	2024-06-26 09:44:30	2024-06-26 09:44:31	1719366271xWsp.mp3	\N		1	2024-06-26 09:50:02	2024-06-26 09:50:02	35
3448	\N	\N	2	1	2024-06-26 09:44:32	2024-06-26 09:44:33	1719366274lTHB.mp3	\N		1	2024-06-26 09:50:02	2024-06-26 09:50:02	35
3449	\N	\N	2	\N	2024-06-26 09:44:34	2024-06-26 09:44:34	1719366275y5kc.mp3	\N		1	2024-06-26 09:50:02	2024-06-26 09:50:02	35
3450	\N	\N	2	1	2024-06-26 09:44:35	2024-06-26 09:44:36	17193662768lVR.mp3	\N		1	2024-06-26 09:50:02	2024-06-26 09:50:02	35
3451	\N	\N	2	\N	2024-06-26 09:44:37	2024-06-26 09:44:37	1719366278Er6h.mp3	\N		1	2024-06-26 09:50:02	2024-06-26 09:50:02	35
3452	\N	\N	2	2	2024-06-26 09:44:38	2024-06-26 09:44:40	1719366281iA1O.mp3	\N		1	2024-06-26 09:50:02	2024-06-26 09:50:02	35
3453	\N	\N	2	1	2024-06-26 09:44:41	2024-06-26 09:44:42	1719366282oV3V.mp3	\N		1	2024-06-26 09:50:02	2024-06-26 09:50:02	35
3454	\N	\N	2	\N	2024-06-26 09:44:43	2024-06-26 09:44:43	1719366283mQTn.mp3	\N		1	2024-06-26 09:50:02	2024-06-26 09:50:02	35
3455	\N	\N	2	\N	2024-06-26 09:44:44	2024-06-26 09:44:44	1719366285fZvQ.mp3	\N		1	2024-06-26 09:50:02	2024-06-26 09:50:02	35
3456	\N	\N	2	\N	2024-06-26 09:44:46	2024-06-26 09:44:46	1719366287WDHF.mp3	\N		1	2024-06-26 09:50:02	2024-06-26 09:50:02	35
3457	\N	\N	2	1	2024-06-26 09:44:47	2024-06-26 09:44:48	1719366288lxLP.mp3	\N		1	2024-06-26 09:50:02	2024-06-26 09:50:02	35
3458	\N	\N	2	\N	2024-06-26 09:44:50	2024-06-26 09:44:50	1719366290NdoV.mp3	\N		1	2024-06-26 09:50:02	2024-06-26 09:50:02	35
3459	\N	\N	2	1	2024-06-26 09:44:56	2024-06-26 09:44:57	1719366298w6N7.mp3	\N		1	2024-06-26 09:50:02	2024-06-26 09:50:02	35
3460	\N	\N	2	\N	2024-06-26 09:44:59	2024-06-26 09:44:59	17193662997uYK.mp3	\N		1	2024-06-26 09:50:02	2024-06-26 09:50:02	35
3461	\N	\N	2	1	2024-06-26 09:45:00	2024-06-26 09:45:01	1719366302REzP.mp3	\N		1	2024-06-26 09:50:02	2024-06-26 09:50:02	35
3462	\N	\N	2	1	2024-06-26 09:45:02	2024-06-26 09:45:03	1719366304lL65.mp3	\N		1	2024-06-26 09:50:02	2024-06-26 09:50:02	35
3463	\N	\N	2	1	2024-06-26 09:45:04	2024-06-26 09:45:05	1719366306Doh8.mp3	\N		1	2024-06-26 09:50:02	2024-06-26 09:50:02	35
3464	\N	\N	2	1	2024-06-26 09:45:06	2024-06-26 09:45:07	1719366307FOSq.mp3	\N		1	2024-06-26 09:50:02	2024-06-26 09:50:02	35
3465	\N	\N	2	1	2024-06-26 09:45:08	2024-06-26 09:45:09	1719366310GCad.mp3	\N		1	2024-06-26 09:50:02	2024-06-26 09:50:02	35
3466	\N	\N	2	1	2024-06-26 09:45:14	2024-06-26 09:45:15	1719366316eFHj.mp3	\N		1	2024-06-26 09:50:02	2024-06-26 09:50:02	35
3467	\N	\N	2	1	2024-06-26 09:45:16	2024-06-26 09:45:17	1719366318OMLr.mp3	\N		1	2024-06-26 09:50:02	2024-06-26 09:50:02	35
3468	\N	\N	2	1	2024-06-26 09:45:19	2024-06-26 09:45:20	1719366321GgMF.mp3	\N		1	2024-06-26 09:50:02	2024-06-26 09:50:02	35
3469	\N	\N	2	2	2024-06-26 10:22:40	2024-06-26 10:22:42	1719368563nxlI.mp3	\N		1	2024-06-26 10:30:02	2024-06-26 10:30:02	35
3470	\N	\N	2	2	2024-06-26 10:22:49	2024-06-26 10:22:51	17193685722wIS.mp3	\N		1	2024-06-26 10:30:02	2024-06-26 10:30:02	35
3471	\N	\N	2	2	2024-06-26 10:22:52	2024-06-26 10:22:54	1719368574y0w8.mp3	\N		1	2024-06-26 10:30:02	2024-06-26 10:30:02	35
3472	\N	\N	2	2	2024-06-26 10:50:56	2024-06-26 10:50:58	1719370260UQCv.mp3	\N		1	2024-06-26 11:00:03	2024-06-26 11:00:03	35
3473	\N	\N	2	3	2024-06-26 10:50:59	2024-06-26 10:51:02	17193702621MoJ.mp3	\N		1	2024-06-26 11:00:03	2024-06-26 11:00:03	35
3474	\N	\N	2	2	2024-06-26 10:51:07	2024-06-26 10:51:09	1719370269Gc26.mp3	\N		1	2024-06-26 11:00:03	2024-06-26 11:00:03	35
3475	\N	\N	2	2	2024-06-26 10:51:10	2024-06-26 10:51:12	1719370272e4YU.mp3	\N		1	2024-06-26 11:00:03	2024-06-26 11:00:03	35
3476	\N	\N	2	3	2024-06-26 10:51:17	2024-06-26 10:51:20	1719370280foD6.mp3	\N		1	2024-06-26 11:00:03	2024-06-26 11:00:03	35
3477	\N	\N	2	2	2024-06-26 10:51:21	2024-06-26 10:51:23	1719370283MioI.mp3	\N		1	2024-06-26 11:00:03	2024-06-26 11:00:03	35
3478	\N	\N	2	2	2024-06-26 10:51:24	2024-06-26 10:51:26	17193702878PfM.mp3	\N		1	2024-06-26 11:00:03	2024-06-26 11:00:03	35
3479	\N	\N	2	2	2024-06-26 10:51:27	2024-06-26 10:51:29	1719370291yAZx.mp3	\N		1	2024-06-26 11:00:03	2024-06-26 11:00:03	35
3480	\N	\N	2	1	2024-06-26 10:51:31	2024-06-26 10:51:32	1719370293jMjN.mp3	\N		1	2024-06-26 11:00:03	2024-06-26 11:00:03	35
3481	\N	\N	2	3	2024-06-26 10:51:33	2024-06-26 10:51:36	1719370297i2Og.mp3	\N		1	2024-06-26 11:00:03	2024-06-26 11:00:03	35
3482	\N	\N	2	2	2024-06-26 10:51:40	2024-06-26 10:51:42	1719370302EBwH.mp3	\N		1	2024-06-26 11:00:03	2024-06-26 11:00:03	35
3483	\N	\N	2	2	2024-06-26 10:51:43	2024-06-26 10:51:45	1719370306CGEZ.mp3	\N		1	2024-06-26 11:00:03	2024-06-26 11:00:03	35
3484	\N	\N	2	3	2024-06-26 10:51:46	2024-06-26 10:51:49	1719370309sSwE.mp3	\N		1	2024-06-26 11:00:03	2024-06-26 11:00:03	35
3485	\N	\N	2	1	2024-06-26 10:51:50	2024-06-26 10:51:51	1719370312PGMx.mp3	\N		1	2024-06-26 11:00:03	2024-06-26 11:00:03	35
3486	\N	\N	2	1	2024-06-26 10:51:55	2024-06-26 10:51:56	1719370317vU4M.mp3	\N		1	2024-06-26 11:00:03	2024-06-26 11:00:03	35
3487	\N	\N	2	2	2024-06-26 10:51:57	2024-06-26 10:51:59	1719370320GcgG.mp3	\N		1	2024-06-26 11:00:03	2024-06-26 11:00:03	35
3488	\N	\N	2	2	2024-06-26 10:52:07	2024-06-26 10:52:09	1719370330IbZ5.mp3	\N		1	2024-06-26 11:00:03	2024-06-26 11:00:03	35
3489	\N	\N	2	1	2024-06-26 10:52:11	2024-06-26 10:52:12	1719370332hIPH.mp3	\N		1	2024-06-26 11:00:03	2024-06-26 11:00:03	35
3490	\N	\N	2	3	2024-06-26 12:16:44	2024-06-26 12:16:47	1719375408OtHk.mp3	\N		1	2024-06-26 12:20:03	2024-06-26 12:20:03	35
3491	\N	\N	2	2	2024-06-26 12:16:59	2024-06-26 12:17:01	1719375422L8tu.mp3	\N		1	2024-06-26 12:20:03	2024-06-26 12:20:03	35
3492	\N	\N	2	2	2024-06-26 12:17:08	2024-06-26 12:17:10	1719375430hH9r.mp3	\N		1	2024-06-26 12:20:03	2024-06-26 12:20:03	35
3493	\N	\N	2	2	2024-06-26 12:17:20	2024-06-26 12:17:22	1719375443gEQM.mp3	\N		1	2024-06-26 12:20:03	2024-06-26 12:20:03	35
3494	\N	\N	2	2	2024-06-26 12:17:24	2024-06-26 12:17:26	1719375446XC7j.mp3	\N		1	2024-06-26 12:20:03	2024-06-26 12:20:03	35
3495	\N	\N	2	2	2024-06-26 12:17:29	2024-06-26 12:17:31	1719375451zHsy.mp3	\N		1	2024-06-26 12:20:03	2024-06-26 12:20:03	35
3496	\N	\N	2	2	2024-06-26 12:17:32	2024-06-26 12:17:34	1719375455Lev4.mp3	\N		1	2024-06-26 12:20:03	2024-06-26 12:20:03	35
3497	\N	\N	2	1	2024-06-26 12:17:39	2024-06-26 12:17:40	1719375461vjVS.mp3	\N		1	2024-06-26 12:20:03	2024-06-26 12:20:03	35
3498	\N	\N	2	2	2024-06-26 12:17:42	2024-06-26 12:17:44	1719375464Fo5q.mp3	\N		1	2024-06-26 12:20:03	2024-06-26 12:20:03	35
3499	\N	\N	2	\N	2024-06-26 12:17:49	2024-06-26 12:17:49	1719375470yHt1.mp3	\N		1	2024-06-26 12:20:03	2024-06-26 12:20:03	35
3500	\N	\N	2	\N	2024-06-26 12:17:50	2024-06-26 12:17:50	1719375470VYJK.mp3	\N		1	2024-06-26 12:20:03	2024-06-26 12:20:03	35
3501	\N	\N	2	1	2024-06-26 12:17:55	2024-06-26 12:17:56	1719375477tcqP.mp3	\N		1	2024-06-26 12:20:03	2024-06-26 12:20:03	35
3502	\N	\N	2	2	2024-06-26 12:17:57	2024-06-26 12:17:59	1719375479cG4v.mp3	\N		1	2024-06-26 12:20:03	2024-06-26 12:20:03	35
3503	\N	\N	2	2	2024-06-26 12:18:00	2024-06-26 12:18:02	1719375483yNWU.mp3	\N		1	2024-06-26 12:20:03	2024-06-26 12:20:03	35
3504	\N	\N	2	1	2024-06-26 12:18:04	2024-06-26 12:18:05	1719375486gpGp.mp3	\N		1	2024-06-26 12:20:03	2024-06-26 12:20:03	35
3505	\N	\N	2	3	2024-06-26 12:18:07	2024-06-26 12:18:10	1719375491Y7Ct.mp3	\N		1	2024-06-26 12:20:03	2024-06-26 12:20:03	35
3506	\N	\N	2	2	2024-06-26 12:18:11	2024-06-26 12:18:13	1719375493tf2Y.mp3	\N		1	2024-06-26 12:20:03	2024-06-26 12:20:03	35
3507	\N	\N	2	1	2024-06-26 12:18:21	2024-06-26 12:18:22	1719375502VyTF.mp3	\N		1	2024-06-26 12:20:03	2024-06-26 12:20:03	35
3508	\N	\N	2	3	2024-06-26 12:18:23	2024-06-26 12:18:26	1719375506J79B.mp3	\N		1	2024-06-26 12:20:03	2024-06-26 12:20:03	35
3509	\N	\N	2	1	2024-06-26 12:18:27	2024-06-26 12:18:28	17193755097VsY.mp3	\N		1	2024-06-26 12:20:03	2024-06-26 12:20:03	35
3510	\N	\N	2	2	2024-06-26 12:28:02	2024-06-26 12:28:04	1719376086J2EJ.mp3	\N		1	2024-06-26 12:30:02	2024-06-26 12:30:02	35
3511	\N	\N	2	1	2024-06-26 12:28:15	2024-06-26 12:28:16	1719376097ByHJ.mp3	\N		1	2024-06-26 12:30:02	2024-06-26 12:30:02	35
3512	\N	\N	2	\N	2024-06-26 12:28:26	2024-06-26 12:28:26	1719376106Fqn5.mp3	\N		1	2024-06-26 12:30:02	2024-06-26 12:30:02	35
3513	\N	\N	2	2	2024-06-26 12:28:27	2024-06-26 12:28:29	1719376109BZPr.mp3	\N		1	2024-06-26 12:30:02	2024-06-26 12:30:02	35
3514	\N	\N	2	1	2024-06-26 12:28:31	2024-06-26 12:28:32	1719376112BzZA.mp3	\N		1	2024-06-26 12:30:02	2024-06-26 12:30:02	35
3515	\N	\N	2	2	2024-06-26 12:28:33	2024-06-26 12:28:35	1719376116IMFU.mp3	\N		1	2024-06-26 12:30:02	2024-06-26 12:30:02	35
3516	\N	\N	2	1	2024-06-26 12:28:37	2024-06-26 12:28:38	1719376118t6j8.mp3	\N		1	2024-06-26 12:30:02	2024-06-26 12:30:02	35
3517	\N	\N	2	2	2024-06-26 12:28:40	2024-06-26 12:28:42	1719376123xzyt.mp3	\N		1	2024-06-26 12:30:02	2024-06-26 12:30:02	35
3518	\N	\N	2	2	2024-06-26 12:28:43	2024-06-26 12:28:45	1719376125pftu.mp3	\N		1	2024-06-26 12:30:02	2024-06-26 12:30:02	35
3519	\N	\N	2	1	2024-06-26 12:28:48	2024-06-26 12:28:49	1719376130Xr60.mp3	\N		1	2024-06-26 12:30:02	2024-06-26 12:30:02	35
3520	\N	\N	2	2	2024-06-26 12:28:50	2024-06-26 12:28:52	1719376132WOay.mp3	\N		1	2024-06-26 12:30:02	2024-06-26 12:30:02	35
3521	\N	\N	2	2	2024-06-26 12:28:57	2024-06-26 12:28:59	1719376140pDXr.mp3	\N		1	2024-06-26 12:30:02	2024-06-26 12:30:02	35
3522	\N	\N	2	4	2024-06-26 12:29:00	2024-06-26 12:29:04	1719376145bZfM.mp3	\N		1	2024-06-26 12:30:02	2024-06-26 12:30:02	35
3523	\N	\N	2	2	2024-06-26 12:29:05	2024-06-26 12:29:07	1719376148Vht7.mp3	\N		1	2024-06-26 12:30:02	2024-06-26 12:30:02	35
3524	\N	\N	2	3	2024-06-26 12:29:09	2024-06-26 12:29:12	1719376153ymXM.mp3	\N		1	2024-06-26 12:30:02	2024-06-26 12:30:02	35
3525	\N	\N	2	2	2024-06-26 12:29:20	2024-06-26 12:29:22	17193761633sUY.mp3	\N		1	2024-06-26 12:30:02	2024-06-26 12:30:02	35
3526	\N	\N	2	2	2024-06-26 12:29:23	2024-06-26 12:29:25	1719376166NA3M.mp3	\N		1	2024-06-26 12:30:02	2024-06-26 12:30:02	35
3527	\N	\N	2	2	2024-06-26 12:29:26	2024-06-26 12:29:28	1719376168t9hf.mp3	\N		1	2024-06-26 12:30:02	2024-06-26 12:30:02	35
3528	\N	\N	2	1	2024-06-26 12:29:29	2024-06-26 12:29:30	1719376170W7on.mp3	\N		1	2024-06-26 12:30:02	2024-06-26 12:30:02	35
3529	\N	\N	2	1	2024-06-26 12:31:44	2024-06-26 12:31:45	17193763061PnM.mp3	\N		1	2024-06-26 12:40:02	2024-06-26 12:40:02	35
3530	\N	\N	2	1	2024-06-26 12:31:46	2024-06-26 12:31:47	171937630741Bj.mp3	\N		1	2024-06-26 12:40:02	2024-06-26 12:40:02	35
3531	\N	\N	2	2	2024-06-26 12:31:49	2024-06-26 12:31:51	1719376312uDak.mp3	\N		1	2024-06-26 12:40:02	2024-06-26 12:40:02	35
3532	\N	\N	2	2	2024-06-26 12:32:01	2024-06-26 12:32:03	1719376323GHo2.mp3	\N		1	2024-06-26 12:40:02	2024-06-26 12:40:02	35
3533	\N	\N	2	2	2024-06-26 12:32:04	2024-06-26 12:32:06	17193763266rkX.mp3	\N		1	2024-06-26 12:40:02	2024-06-26 12:40:02	35
3534	\N	\N	2	3	2024-06-26 12:32:07	2024-06-26 12:32:10	1719376330jj1h.mp3	\N		1	2024-06-26 12:40:02	2024-06-26 12:40:02	35
3535	\N	\N	2	2	2024-06-26 12:32:11	2024-06-26 12:32:13	1719376334v6v1.mp3	\N		1	2024-06-26 12:40:02	2024-06-26 12:40:02	35
3536	\N	\N	2	1	2024-06-26 12:43:30	2024-06-26 12:43:31	1719377012lYTp.mp3	\N		1	2024-06-26 12:50:03	2024-06-26 12:50:03	35
3537	\N	\N	2	4	2024-06-26 12:43:32	2024-06-26 12:43:36	17193770178sbp.mp3	\N		1	2024-06-26 12:50:03	2024-06-26 12:50:03	35
3538	\N	\N	2	2	2024-06-26 12:43:37	2024-06-26 12:43:39	1719377020WqZj.mp3	\N		1	2024-06-26 12:50:03	2024-06-26 12:50:03	35
3539	\N	\N	2	2	2024-06-26 12:43:51	2024-06-26 12:43:53	17193770340SWG.mp3	\N		1	2024-06-26 12:50:03	2024-06-26 12:50:03	35
3540	\N	\N	2	1	2024-06-26 12:43:59	2024-06-26 12:44:00	1719377040rfIf.mp3	\N		1	2024-06-26 12:50:03	2024-06-26 12:50:03	35
3541	\N	\N	2	2	2024-06-26 12:44:03	2024-06-26 12:44:05	1719377047kRuW.mp3	\N		1	2024-06-26 12:50:03	2024-06-26 12:50:03	35
3542	\N	\N	2	2	2024-06-26 12:44:06	2024-06-26 12:44:08	1719377049B8H1.mp3	\N		1	2024-06-26 12:50:03	2024-06-26 12:50:03	35
3543	\N	\N	2	2	2024-06-26 12:44:09	2024-06-26 12:44:11	1719377052kiGn.mp3	\N		1	2024-06-26 12:50:03	2024-06-26 12:50:03	35
3544	\N	\N	2	3	2024-06-26 12:44:15	2024-06-26 12:44:18	1719377059727L.mp3	\N		1	2024-06-26 12:50:03	2024-06-26 12:50:03	35
3545	\N	\N	2	2	2024-06-26 12:44:20	2024-06-26 12:44:22	1719377063ExYI.mp3	\N		1	2024-06-26 12:50:03	2024-06-26 12:50:03	35
3546	\N	\N	2	1	2024-06-26 12:44:25	2024-06-26 12:44:26	1719377067vteQ.mp3	\N		1	2024-06-26 12:50:03	2024-06-26 12:50:03	35
3547	\N	\N	2	2	2024-06-26 12:44:28	2024-06-26 12:44:30	1719377071V4Hu.mp3	\N		1	2024-06-26 12:50:03	2024-06-26 12:50:03	35
3548	\N	\N	2	4	2024-06-26 13:16:35	2024-06-26 13:16:39	1719379000GMOY.mp3	\N		1	2024-06-26 13:20:03	2024-06-26 13:20:03	35
3549	\N	\N	2	2	2024-06-26 13:16:41	2024-06-26 13:16:43	1719379004F8y6.mp3	\N		1	2024-06-26 13:20:03	2024-06-26 13:20:03	35
3550	\N	\N	2	1	2024-06-26 13:16:44	2024-06-26 13:16:45	17193790068WXo.mp3	\N		1	2024-06-26 13:20:03	2024-06-26 13:20:03	35
3551	\N	\N	2	1	2024-06-26 13:16:47	2024-06-26 13:16:48	1719379009EEXS.mp3	\N		1	2024-06-26 13:20:03	2024-06-26 13:20:03	35
3552	\N	\N	2	5	2024-06-26 13:16:51	2024-06-26 13:16:56	1719379017bMjW.mp3	\N		1	2024-06-26 13:20:03	2024-06-26 13:20:03	35
3553	\N	\N	2	2	2024-06-26 14:46:15	2024-06-26 14:46:17	17193843782Mov.mp3	\N		1	2024-06-26 14:50:03	2024-06-26 14:50:03	35
3554	\N	\N	2	1	2024-06-26 14:46:20	2024-06-26 14:46:21	1719384381Bb0t.mp3	\N		1	2024-06-26 14:50:03	2024-06-26 14:50:03	35
3555	\N	\N	2	2	2024-06-26 14:46:25	2024-06-26 14:46:27	1719384388NA4D.mp3	\N		1	2024-06-26 14:50:03	2024-06-26 14:50:03	35
3556	\N	\N	2	1	2024-06-26 14:46:36	2024-06-26 14:46:37	1719384398pys5.mp3	\N		1	2024-06-26 14:50:03	2024-06-26 14:50:03	35
3557	\N	\N	2	1	2024-06-26 14:46:38	2024-06-26 14:46:39	1719384400IJkr.mp3	\N		1	2024-06-26 14:50:03	2024-06-26 14:50:03	35
3558	\N	\N	2	2	2024-06-26 14:46:41	2024-06-26 14:46:43	1719384403hZMx.mp3	\N		1	2024-06-26 14:50:03	2024-06-26 14:50:03	35
3559	\N	\N	2	1	2024-06-26 14:46:44	2024-06-26 14:46:45	1719384406smUk.mp3	\N		1	2024-06-26 14:50:03	2024-06-26 14:50:03	35
3560	\N	\N	2	1	2024-06-26 14:46:57	2024-06-26 14:46:58	17193844203ESB.mp3	\N		1	2024-06-26 14:50:03	2024-06-26 14:50:03	35
3561	\N	\N	2	1	2024-06-26 14:47:00	2024-06-26 14:47:01	1719384422WoGq.mp3	\N		1	2024-06-26 14:50:03	2024-06-26 14:50:03	35
3562	\N	\N	2	2	2024-06-26 14:47:03	2024-06-26 14:47:05	1719384425bJat.mp3	\N		1	2024-06-26 14:50:03	2024-06-26 14:50:03	35
3563	\N	\N	2	1	2024-06-26 14:47:08	2024-06-26 14:47:09	1719384429iVFN.mp3	\N		1	2024-06-26 14:50:03	2024-06-26 14:50:03	35
3564	\N	\N	2	1	2024-06-26 14:47:11	2024-06-26 14:47:12	1719384433JfPu.mp3	\N		1	2024-06-26 14:50:03	2024-06-26 14:50:03	35
3565	\N	\N	2	2	2024-06-26 14:47:16	2024-06-26 14:47:18	1719384439cyV9.mp3	\N		1	2024-06-26 14:50:03	2024-06-26 14:50:03	35
3566	\N	\N	2	2	2024-06-26 14:47:19	2024-06-26 14:47:21	1719384442Pztg.mp3	\N		1	2024-06-26 14:50:03	2024-06-26 14:50:03	35
3567	\N	\N	2	2	2024-06-26 14:47:32	2024-06-26 14:47:34	1719384454OeXg.mp3	\N		1	2024-06-26 14:50:03	2024-06-26 14:50:03	35
3568	\N	\N	2	1	2024-06-26 14:47:43	2024-06-26 14:47:44	1719384465yroj.mp3	\N		1	2024-06-26 14:50:03	2024-06-26 14:50:03	35
3569	\N	\N	2	2	2024-06-26 14:47:45	2024-06-26 14:47:47	1719384467EqpP.mp3	\N		1	2024-06-26 14:50:03	2024-06-26 14:50:03	35
3570	\N	\N	2	2	2024-06-26 14:47:48	2024-06-26 14:47:50	1719384470AwQq.mp3	\N		1	2024-06-26 14:50:03	2024-06-26 14:50:03	35
3571	\N	\N	2	1	2024-06-26 14:47:51	2024-06-26 14:47:52	17193844727mXc.mp3	\N		1	2024-06-26 14:50:03	2024-06-26 14:50:03	35
3572	\N	\N	2	1	2024-06-26 14:48:02	2024-06-26 14:48:03	1719384483KpGX.mp3	\N		1	2024-06-26 14:50:03	2024-06-26 14:50:03	35
3573	\N	\N	2	2	2024-06-26 14:48:04	2024-06-26 14:48:06	1719384486wYJA.mp3	\N		1	2024-06-26 14:50:03	2024-06-26 14:50:03	35
3574	\N	\N	2	1	2024-06-26 14:48:09	2024-06-26 14:48:10	1719384491eFF7.mp3	\N		1	2024-06-26 14:50:03	2024-06-26 14:50:03	35
3575	\N	\N	2	1	2024-06-26 14:48:12	2024-06-26 14:48:13	1719384494n1gx.mp3	\N		1	2024-06-26 14:50:03	2024-06-26 14:50:03	35
3576	\N	\N	2	1	2024-06-26 14:48:15	2024-06-26 14:48:16	1719384497sKG8.mp3	\N		1	2024-06-26 14:50:03	2024-06-26 14:50:03	35
3577	\N	\N	2	2	2024-06-26 14:48:20	2024-06-26 14:48:22	1719384502figo.mp3	\N		1	2024-06-26 14:50:03	2024-06-26 14:50:03	35
3578	\N	\N	2	2	2024-06-26 14:48:23	2024-06-26 14:48:25	1719384506bKas.mp3	\N		1	2024-06-26 14:50:03	2024-06-26 14:50:03	35
3579	\N	\N	2	1	2024-06-26 14:48:39	2024-06-26 14:48:40	1719384520VIx5.mp3	\N		1	2024-06-26 14:50:03	2024-06-26 14:50:03	35
3580	\N	\N	2	1	2024-06-26 14:48:41	2024-06-26 14:48:42	1719384524dmL7.mp3	\N		1	2024-06-26 14:50:03	2024-06-26 14:50:03	35
3581	\N	\N	2	1	2024-06-26 14:48:44	2024-06-26 14:48:45	1719384526wC2p.mp3	\N		1	2024-06-26 14:50:03	2024-06-26 14:50:03	35
3582	\N	\N	2	1	2024-06-26 14:48:57	2024-06-26 14:48:58	1719384539I74M.mp3	\N		1	2024-06-26 14:50:03	2024-06-26 14:50:03	35
3583	\N	\N	2	2	2024-06-26 14:49:11	2024-06-26 14:49:13	1719384555HbOR.mp3	\N		1	2024-06-26 14:50:03	2024-06-26 14:50:03	35
3584	\N	\N	2	1	2024-06-26 14:49:15	2024-06-26 14:49:16	1719384556lYZg.mp3	\N		1	2024-06-26 14:50:03	2024-06-26 14:50:03	35
3585	\N	\N	2	2	2024-06-26 14:49:17	2024-06-26 14:49:19	1719384559oP5k.mp3	\N		1	2024-06-26 14:50:03	2024-06-26 14:50:03	35
3586	\N	\N	2	1	2024-06-26 14:49:20	2024-06-26 14:49:21	1719384562zh3N.mp3	\N		1	2024-06-26 14:50:03	2024-06-26 14:50:03	35
3587	\N	\N	2	2	2024-06-26 14:49:26	2024-06-26 14:49:28	17193845686dtG.mp3	\N		1	2024-06-26 14:50:03	2024-06-26 14:50:03	35
3588	\N	\N	2	1	2024-06-26 14:49:29	2024-06-26 14:49:30	1719384571FyPT.mp3	\N		1	2024-06-26 14:50:03	2024-06-26 14:50:03	35
3589	\N	\N	2	2	2024-06-26 14:49:42	2024-06-26 14:49:44	1719384585dBQ0.mp3	\N		1	2024-06-26 14:50:03	2024-06-26 14:50:03	35
3590	\N	\N	2	\N	2024-06-26 14:49:54	2024-06-26 14:49:54	1719384595yYIP.mp3	\N		1	2024-06-26 14:50:03	2024-06-26 14:50:03	35
3591	\N	\N	2	2	2024-06-26 14:49:56	2024-06-26 14:49:58	17193845980btU.mp3	\N		1	2024-06-26 14:50:03	2024-06-26 14:50:03	35
3592	\N	\N	2	1	2024-06-26 14:49:59	2024-06-26 14:50:00	1719384601n9e3.mp3	\N		1	2024-06-26 14:50:03	2024-06-26 14:50:03	35
3593	\N	\N	2	1	2024-06-26 14:50:04	2024-06-26 14:50:05	1719384606QnTJ.mp3	\N		1	2024-06-26 15:00:02	2024-06-26 15:00:02	35
3594	\N	\N	2	1	2024-06-26 14:50:07	2024-06-26 14:50:08	17193846090Pcn.mp3	\N		1	2024-06-26 15:00:02	2024-06-26 15:00:02	35
3595	\N	\N	2	\N	2024-06-26 14:50:11	2024-06-26 14:50:11	1719384612L3J9.mp3	\N		1	2024-06-26 15:00:02	2024-06-26 15:00:02	35
3596	\N	\N	2	\N	2024-06-26 14:50:13	2024-06-26 14:50:13	1719384614XWeS.mp3	\N		1	2024-06-26 15:00:02	2024-06-26 15:00:02	35
3597	\N	\N	2	\N	2024-06-26 14:50:15	2024-06-26 14:50:15	17193846161XZD.mp3	\N		1	2024-06-26 15:00:02	2024-06-26 15:00:02	35
3598	\N	\N	2	\N	2024-06-26 14:50:17	2024-06-26 14:50:17	1719384618gOOA.mp3	\N		1	2024-06-26 15:00:02	2024-06-26 15:00:02	35
3599	\N	\N	2	\N	2024-06-26 14:50:19	2024-06-26 14:50:19	1719384620WodF.mp3	\N		1	2024-06-26 15:00:02	2024-06-26 15:00:02	35
3600	\N	\N	2	\N	2024-06-26 14:50:21	2024-06-26 14:50:21	1719384622UJ56.mp3	\N		1	2024-06-26 15:00:02	2024-06-26 15:00:02	35
3601	\N	\N	2	\N	2024-06-26 14:50:21	2024-06-26 14:50:21	17193846229zGB.mp3	\N		1	2024-06-26 15:00:02	2024-06-26 15:00:02	35
3602	\N	\N	2	\N	2024-06-26 14:50:22	2024-06-26 14:50:22	1719384623jp6R.mp3	\N		1	2024-06-26 15:00:02	2024-06-26 15:00:02	35
3603	\N	\N	2	\N	2024-06-26 14:50:23	2024-06-26 14:50:23	1719384623K4Fd.mp3	\N		1	2024-06-26 15:00:02	2024-06-26 15:00:02	35
3604	\N	\N	2	\N	2024-06-26 14:50:24	2024-06-26 14:50:24	1719384626nHeb.mp3	\N		1	2024-06-26 15:00:02	2024-06-26 15:00:02	35
3605	\N	\N	2	\N	2024-06-26 14:50:25	2024-06-26 14:50:25	1719384626vFq6.mp3	\N		1	2024-06-26 15:00:02	2024-06-26 15:00:02	35
3606	\N	\N	2	1	2024-06-26 14:50:26	2024-06-26 14:50:27	1719384628kTGs.mp3	\N		1	2024-06-26 15:00:02	2024-06-26 15:00:02	35
3607	\N	\N	2	2	2024-06-26 14:50:33	2024-06-26 14:50:35	17193846360fia.mp3	\N		1	2024-06-26 15:00:02	2024-06-26 15:00:02	35
3608	\N	\N	2	2	2024-06-26 14:50:35	2024-06-26 14:50:37	1719384638lmBW.mp3	\N		1	2024-06-26 15:00:02	2024-06-26 15:00:02	35
3609	\N	\N	2	1	2024-06-26 14:50:40	2024-06-26 14:50:41	1719384642quw1.mp3	\N		1	2024-06-26 15:00:02	2024-06-26 15:00:02	35
3610	\N	\N	2	3	2024-06-26 14:50:44	2024-06-26 14:50:47	1719384649Osdc.mp3	\N		1	2024-06-26 15:00:02	2024-06-26 15:00:02	35
3611	\N	\N	2	2	2024-06-26 14:50:50	2024-06-26 14:50:52	1719384653W29P.mp3	\N		1	2024-06-26 15:00:02	2024-06-26 15:00:02	35
3612	\N	\N	2	2	2024-06-26 14:51:06	2024-06-26 14:51:08	1719384669LunN.mp3	\N		1	2024-06-26 15:00:02	2024-06-26 15:00:02	35
3613	\N	\N	2	1	2024-06-26 14:51:08	2024-06-26 14:51:09	1719384670dUFl.mp3	\N		1	2024-06-26 15:00:02	2024-06-26 15:00:02	35
3614	\N	\N	2	\N	2024-06-26 14:51:12	2024-06-26 14:51:12	1719384673QcU6.mp3	\N		1	2024-06-26 15:00:02	2024-06-26 15:00:02	35
3615	\N	\N	2	\N	2024-06-26 14:51:14	2024-06-26 14:51:14	1719384675FVUw.mp3	\N		1	2024-06-26 15:00:02	2024-06-26 15:00:02	35
3616	\N	\N	2	2	2024-06-26 14:51:15	2024-06-26 14:51:17	1719384678CVTO.mp3	\N		1	2024-06-26 15:00:02	2024-06-26 15:00:02	35
3617	\N	\N	2	2	2024-06-26 14:51:28	2024-06-26 14:51:30	1719384691CYBV.mp3	\N		1	2024-06-26 15:00:02	2024-06-26 15:00:02	35
3618	\N	\N	2	2	2024-06-26 14:51:32	2024-06-26 14:51:34	17193846948Z4y.mp3	\N		1	2024-06-26 15:00:02	2024-06-26 15:00:02	35
3619	\N	\N	2	1	2024-06-26 14:53:12	2024-06-26 14:53:13	17193847946O8K.mp3	\N		1	2024-06-26 15:00:02	2024-06-26 15:00:02	35
3620	\N	\N	2	1	2024-06-26 14:53:14	2024-06-26 14:53:15	1719384796CY59.mp3	\N		1	2024-06-26 15:00:02	2024-06-26 15:00:02	35
3621	\N	\N	2	1	2024-06-26 14:53:17	2024-06-26 14:53:18	1719384799PE9j.mp3	\N		1	2024-06-26 15:00:02	2024-06-26 15:00:02	35
3622	\N	\N	2	3	2024-06-26 14:53:22	2024-06-26 14:53:25	1719384805S6ZJ.mp3	\N		1	2024-06-26 15:00:02	2024-06-26 15:00:02	35
3623	\N	\N	2	1	2024-06-26 14:53:26	2024-06-26 14:53:27	1719384807o8ux.mp3	\N		1	2024-06-26 15:00:02	2024-06-26 15:00:02	35
3624	\N	\N	2	2	2024-06-26 14:53:28	2024-06-26 14:53:30	17193848100jzg.mp3	\N		1	2024-06-26 15:00:02	2024-06-26 15:00:02	35
3625	\N	\N	2	3	2024-06-26 15:25:12	2024-06-26 15:25:15	1719386716B5kT.mp3	\N		1	2024-06-26 15:30:02	2024-06-26 15:30:02	35
3626	\N	\N	2	3	2024-06-26 15:25:19	2024-06-26 15:25:22	1719386723fTvz.mp3	\N		1	2024-06-26 15:30:02	2024-06-26 15:30:02	35
3627	\N	\N	2	2	2024-06-26 15:25:30	2024-06-26 15:25:32	1719386734bDTz.mp3	\N		1	2024-06-26 15:30:02	2024-06-26 15:30:02	35
3628	\N	\N	2	3	2024-06-26 15:25:33	2024-06-26 15:25:36	1719386737wb5H.mp3	\N		1	2024-06-26 15:30:02	2024-06-26 15:30:02	35
3629	\N	\N	2	3	2024-06-26 15:25:37	2024-06-26 15:25:40	1719386740DpDt.mp3	\N		1	2024-06-26 15:30:02	2024-06-26 15:30:02	35
3630	\N	\N	2	2	2024-06-26 15:25:43	2024-06-26 15:25:45	1719386745qc7K.mp3	\N		1	2024-06-26 15:30:02	2024-06-26 15:30:02	35
3631	\N	\N	2	3	2024-06-26 15:25:46	2024-06-26 15:25:49	17193867505Nwr.mp3	\N		1	2024-06-26 15:30:02	2024-06-26 15:30:02	35
3632	\N	\N	2	2	2024-06-26 15:25:51	2024-06-26 15:25:53	1719386754GG0P.mp3	\N		1	2024-06-26 15:30:02	2024-06-26 15:30:02	35
3633	\N	\N	2	2	2024-06-26 16:08:54	2024-06-26 16:08:56	1719389336M2Hv.mp3	\N		1	2024-06-26 16:10:03	2024-06-26 16:10:03	35
3634	\N	\N	2	2	2024-06-26 16:08:58	2024-06-26 16:09:00	1719389340LTd3.mp3	\N		1	2024-06-26 16:10:03	2024-06-26 16:10:03	35
3635	\N	\N	2	2	2024-06-26 16:09:18	2024-06-26 16:09:20	1719389360cMDi.mp3	\N		1	2024-06-26 16:10:03	2024-06-26 16:10:03	35
3636	\N	\N	2	2	2024-06-26 16:09:21	2024-06-26 16:09:23	1719389363z1Uq.mp3	\N		1	2024-06-26 16:10:03	2024-06-26 16:10:03	35
3637	\N	\N	2	2	2024-06-26 16:09:32	2024-06-26 16:09:34	17193893751DkA.mp3	\N		1	2024-06-26 16:10:03	2024-06-26 16:10:03	35
3638	\N	\N	2	2	2024-06-26 16:09:42	2024-06-26 16:09:44	17193893844X6M.mp3	\N		1	2024-06-26 16:10:03	2024-06-26 16:10:03	35
3639	\N	\N	2	2	2024-06-26 16:10:01	2024-06-26 16:10:03	1719389403AsKG.mp3	\N		1	2024-06-26 16:20:03	2024-06-26 16:20:03	35
3640	\N	\N	2	\N	2024-06-26 16:10:10	2024-06-26 16:10:10	1719389411P9G7.mp3	\N		1	2024-06-26 16:20:03	2024-06-26 16:20:03	35
3641	\N	\N	2	2	2024-06-26 16:10:14	2024-06-26 16:10:16	1719389416oUss.mp3	\N		1	2024-06-26 16:20:03	2024-06-26 16:20:03	35
3642	\N	\N	2	2	2024-06-26 16:10:19	2024-06-26 16:10:21	17193894228ozT.mp3	\N		1	2024-06-26 16:20:03	2024-06-26 16:20:03	35
3643	\N	\N	2	2	2024-06-26 16:10:39	2024-06-26 16:10:41	1719389442bNvI.mp3	\N		1	2024-06-26 16:20:03	2024-06-26 16:20:03	35
3644	\N	\N	2	1	2024-06-26 16:10:42	2024-06-26 16:10:43	1719389444RCw3.mp3	\N		1	2024-06-26 16:20:03	2024-06-26 16:20:03	35
3645	\N	\N	2	25584	2024-06-26 09:08:13	2024-06-26 16:14:37	1719389678T7Y1.mp3	\N		1	2024-06-26 16:20:03	2024-06-26 16:20:03	35
3646	\N	\N	2	25588	2024-06-26 09:08:16	2024-06-26 16:14:44	1719389684LD4b.mp3	\N		1	2024-06-26 16:20:03	2024-06-26 16:20:03	35
3647	\N	\N	2	25597	2024-06-26 09:08:18	2024-06-26 16:14:55	1719389695Zbuu.mp3	\N		1	2024-06-26 16:20:03	2024-06-26 16:20:03	35
3648	\N	\N	2	25605	2024-06-26 09:08:20	2024-06-26 16:15:05	1719389707KdNQ.mp3	\N		1	2024-06-26 16:20:03	2024-06-26 16:20:03	35
3649	\N	\N	2	25620	2024-06-26 09:09:43	2024-06-26 16:16:43	1719389804DBTe.mp3	\N		1	2024-06-26 16:20:03	2024-06-26 16:20:03	35
3650	\N	\N	2	25628	2024-06-26 09:09:46	2024-06-26 16:16:54	17193898155y43.mp3	\N		1	2024-06-26 16:20:03	2024-06-26 16:20:03	35
3651	\N	\N	2	25637	2024-06-26 09:09:48	2024-06-26 16:17:05	1719389826StpB.mp3	\N		1	2024-06-26 16:20:03	2024-06-26 16:20:03	35
3652	\N	\N	2	25640	2024-06-26 09:09:50	2024-06-26 16:17:10	1719389831wRwm.mp3	\N		1	2024-06-26 16:20:03	2024-06-26 16:20:03	35
3653	\N	\N	2	25650	2024-06-26 09:09:52	2024-06-26 16:17:22	1719389843imYr.mp3	\N		1	2024-06-26 16:20:03	2024-06-26 16:20:03	35
3654	\N	\N	2	2	2024-06-26 16:17:33	2024-06-26 16:17:35	1719389855rLRN.mp3	\N		1	2024-06-26 16:20:03	2024-06-26 16:20:03	35
3655	\N	\N	2	3	2024-06-26 16:17:47	2024-06-26 16:17:50	17193898713XoT.mp3	\N		1	2024-06-26 16:20:03	2024-06-26 16:20:03	35
3656	\N	\N	2	3	2024-06-26 16:18:13	2024-06-26 16:18:16	1719389897izxZ.mp3	\N		1	2024-06-26 16:20:03	2024-06-26 16:20:03	35
3657	\N	\N	2	3	2024-06-26 16:18:25	2024-06-26 16:18:28	1719389908pBYo.mp3	\N		1	2024-06-26 16:20:03	2024-06-26 16:20:03	35
3658	\N	\N	2	2	2024-06-26 16:18:29	2024-06-26 16:18:31	1719389912SEeK.mp3	\N		1	2024-06-26 16:20:03	2024-06-26 16:20:03	35
3659	\N	\N	2	2	2024-06-26 16:18:32	2024-06-26 16:18:34	1719389914jTdW.mp3	\N		1	2024-06-26 16:20:03	2024-06-26 16:20:03	35
3660	\N	\N	2	2	2024-06-26 16:18:51	2024-06-26 16:18:53	1719389933dBsq.mp3	\N		1	2024-06-26 16:20:03	2024-06-26 16:20:03	35
3661	\N	\N	2	2	2024-06-26 16:19:05	2024-06-26 16:19:07	1719389948rNp6.mp3	\N		1	2024-06-26 16:20:03	2024-06-26 16:20:03	35
3662	\N	\N	2	2	2024-06-26 16:20:27	2024-06-26 16:20:29	1719390030sPCm.mp3	\N		1	2024-06-26 16:30:02	2024-06-26 16:30:02	35
3663	\N	\N	2	25746	2024-06-26 09:22:53	2024-06-26 16:31:59	17193907191eST.mp3	\N		1	2024-06-26 16:40:03	2024-06-26 16:40:03	35
3664	\N	\N	2	25738	2024-06-26 09:40:04	2024-06-26 16:49:02	1719391742Jw7Y.mp3	\N		1	2024-06-26 16:50:02	2024-06-26 16:50:02	35
3665	\N	\N	2	25747	2024-06-26 09:40:06	2024-06-26 16:49:13	1719391753SE3J.mp3	\N		1	2024-06-26 16:50:02	2024-06-26 16:50:02	35
3666	\N	\N	2	25718	2024-06-26 09:44:17	2024-06-26 16:52:55	1719391976pHhQ.mp3	\N		1	2024-06-26 17:00:02	2024-06-26 17:00:02	35
3667	\N	\N	2	25726	2024-06-26 09:44:20	2024-06-26 16:53:06	1719391986XiTc.mp3	\N		1	2024-06-26 17:00:02	2024-06-26 17:00:02	35
3668	\N	\N	2	\N	2024-06-26 17:23:24	2024-06-26 17:23:24	1719393804et2p.mp3	\N		1	2024-06-26 17:30:02	2024-06-26 17:30:02	35
3669	\N	\N	2	3	2024-06-26 17:23:24	2024-06-26 17:23:27	1719393808SY66.mp3	\N		1	2024-06-26 17:30:02	2024-06-26 17:30:02	35
3670	\N	\N	2	3	2024-06-26 17:23:35	2024-06-26 17:23:38	1719393819JzX3.mp3	\N		1	2024-06-26 17:30:02	2024-06-26 17:30:02	35
3671	\N	\N	2	3	2024-06-26 17:23:41	2024-06-26 17:23:44	171939382512Y4.mp3	\N		1	2024-06-26 17:30:02	2024-06-26 17:30:02	35
3672	\N	\N	2	\N	2024-06-26 17:23:53	2024-06-26 17:23:53	1719393834RGyN.mp3	\N		1	2024-06-26 17:30:02	2024-06-26 17:30:02	35
3673	\N	\N	2	2	2024-06-26 17:23:55	2024-06-26 17:23:57	1719393837rljK.mp3	\N		1	2024-06-26 17:30:02	2024-06-26 17:30:02	35
3674	\N	\N	2	1	2024-06-26 17:23:58	2024-06-26 17:23:59	1719393840KulA.mp3	\N		1	2024-06-26 17:30:02	2024-06-26 17:30:02	35
3675	\N	\N	2	2	2024-06-26 17:24:02	2024-06-26 17:24:04	1719393846oakE.mp3	\N		1	2024-06-26 17:30:02	2024-06-26 17:30:02	35
3676	\N	\N	2	2	2024-06-26 17:24:06	2024-06-26 17:24:08	1719393848CDE4.mp3	\N		1	2024-06-26 17:30:02	2024-06-26 17:30:02	35
3677	\N	\N	2	1	2024-06-26 17:24:12	2024-06-26 17:24:13	1719393855QBu7.mp3	\N		1	2024-06-26 17:30:02	2024-06-26 17:30:02	35
3678	\N	\N	2	2	2024-06-26 17:24:14	2024-06-26 17:24:16	1719393857OAPg.mp3	\N		1	2024-06-26 17:30:02	2024-06-26 17:30:02	35
3679	\N	\N	2	2	2024-06-26 17:25:19	2024-06-26 17:25:21	1719393921q8II.mp3	\N		1	2024-06-26 17:30:02	2024-06-26 17:30:02	35
3680	\N	\N	2	2	2024-06-26 17:25:23	2024-06-26 17:25:25	1719393926Elhd.mp3	\N		1	2024-06-26 17:30:02	2024-06-26 17:30:02	35
3681	\N	\N	2	2	2024-06-26 17:25:29	2024-06-26 17:25:31	17193939323CZG.mp3	\N		1	2024-06-26 17:30:02	2024-06-26 17:30:02	35
3682	\N	\N	2	1	2024-06-26 17:25:32	2024-06-26 17:25:33	1719393933NwRR.mp3	\N		1	2024-06-26 17:30:02	2024-06-26 17:30:02	35
3683	\N	\N	2	2	2024-06-26 17:25:37	2024-06-26 17:25:39	1719393939i8yI.mp3	\N		1	2024-06-26 17:30:02	2024-06-26 17:30:02	35
3684	\N	\N	2	1	2024-06-26 17:25:40	2024-06-26 17:25:41	1719393941f8Y3.mp3	\N		1	2024-06-26 17:30:02	2024-06-26 17:30:02	35
3685	\N	\N	2	1	2024-06-26 17:25:45	2024-06-26 17:25:46	1719393947CZJO.mp3	\N		1	2024-06-26 17:30:02	2024-06-26 17:30:02	35
3686	\N	\N	2	1	2024-06-26 17:25:48	2024-06-26 17:25:49	17193939501Q0S.mp3	\N		1	2024-06-26 17:30:02	2024-06-26 17:30:02	35
3687	\N	\N	2	2	2024-06-26 17:25:52	2024-06-26 17:25:54	1719393955bcxU.mp3	\N		1	2024-06-26 17:30:02	2024-06-26 17:30:02	35
3688	\N	\N	2	2	2024-06-26 17:26:11	2024-06-26 17:26:13	1719393973Iqvu.mp3	\N		1	2024-06-26 17:30:02	2024-06-26 17:30:02	35
3689	\N	\N	2	1	2024-06-26 17:26:18	2024-06-26 17:26:19	1719393980qrrz.mp3	\N		1	2024-06-26 17:30:02	2024-06-26 17:30:02	35
3690	\N	\N	2	2	2024-06-26 17:26:21	2024-06-26 17:26:23	17193939833NUy.mp3	\N		1	2024-06-26 17:30:02	2024-06-26 17:30:02	35
3691	\N	\N	2	1	2024-06-26 17:26:24	2024-06-26 17:26:25	17193939865AQL.mp3	\N		1	2024-06-26 17:30:02	2024-06-26 17:30:02	35
3692	\N	\N	2	1	2024-06-26 17:26:26	2024-06-26 17:26:27	1719393988vx0Z.mp3	\N		1	2024-06-26 17:30:02	2024-06-26 17:30:02	35
3693	\N	\N	2	1	2024-06-26 17:26:29	2024-06-26 17:26:30	1719393991U9Zp.mp3	\N		1	2024-06-26 17:30:02	2024-06-26 17:30:02	35
3694	\N	\N	2	3	2024-06-26 17:28:33	2024-06-26 17:28:36	1719394117MZWU.mp3	\N		1	2024-06-26 17:30:02	2024-06-26 17:30:02	35
3695	\N	\N	2	1	2024-06-26 17:28:43	2024-06-26 17:28:44	1719394125AThn.mp3	\N		1	2024-06-26 17:30:02	2024-06-26 17:30:02	35
3696	\N	\N	2	3	2024-06-26 17:28:53	2024-06-26 17:28:56	1719394137L7lH.mp3	\N		1	2024-06-26 17:30:02	2024-06-26 17:30:02	35
3697	\N	\N	2	1	2024-06-26 17:28:59	2024-06-26 17:29:00	1719394141rFX0.mp3	\N		1	2024-06-26 17:30:02	2024-06-26 17:30:02	35
3698	\N	\N	2	2	2024-06-26 17:29:07	2024-06-26 17:29:09	1719394151z6Ya.mp3	\N		1	2024-06-26 17:30:02	2024-06-26 17:30:02	35
3699	\N	\N	2	1	2024-06-26 17:29:11	2024-06-26 17:29:12	1719394153sA0o.mp3	\N		1	2024-06-26 17:30:02	2024-06-26 17:30:02	35
3700	\N	\N	2	2	2024-06-26 17:29:14	2024-06-26 17:29:16	1719394157J679.mp3	\N		1	2024-06-26 17:30:02	2024-06-26 17:30:02	35
3701	\N	\N	2	2	2024-06-26 17:29:18	2024-06-26 17:29:20	1719394160DXvV.mp3	\N		1	2024-06-26 17:30:02	2024-06-26 17:30:02	35
3702	\N	\N	2	2	2024-06-26 17:29:21	2024-06-26 17:29:23	1719394164YWCE.mp3	\N		1	2024-06-26 17:30:02	2024-06-26 17:30:02	35
3703	\N	\N	2	2	2024-06-26 17:29:27	2024-06-26 17:29:29	1719394170ImeR.mp3	\N		1	2024-06-26 17:30:02	2024-06-26 17:30:02	35
3704	\N	\N	2	1	2024-06-26 17:29:32	2024-06-26 17:29:33	17193941748q50.mp3	\N		1	2024-06-26 17:30:02	2024-06-26 17:30:02	35
3705	\N	\N	2	4	2024-06-26 17:29:56	2024-06-26 17:30:00	17193942010DIl.mp3	\N		1	2024-06-26 17:30:02	2024-06-26 17:30:02	35
3706	\N	\N	2	5	2024-06-26 17:30:01	2024-06-26 17:30:06	1719394207lrm1.mp3	\N		1	2024-06-26 17:40:03	2024-06-26 17:40:03	35
3707	\N	\N	2	3	2024-06-26 17:30:11	2024-06-26 17:30:14	1719394215STyr.mp3	\N		1	2024-06-26 17:40:03	2024-06-26 17:40:03	35
3708	\N	\N	2	3	2024-06-26 17:30:19	2024-06-26 17:30:22	1719394222MoeB.mp3	\N		1	2024-06-26 17:40:03	2024-06-26 17:40:03	35
3709	\N	\N	2	3	2024-06-26 17:30:23	2024-06-26 17:30:26	17193942273z7M.mp3	\N		1	2024-06-26 17:40:03	2024-06-26 17:40:03	35
3710	\N	\N	2	3	2024-06-26 17:32:20	2024-06-26 17:32:23	1719394345CN9s.mp3	\N		1	2024-06-26 17:40:03	2024-06-26 17:40:03	35
3711	\N	\N	2	2	2024-06-26 17:32:31	2024-06-26 17:32:33	1719394354Svy1.mp3	\N		1	2024-06-26 17:40:03	2024-06-26 17:40:03	35
3712	\N	\N	2	2	2024-06-26 17:32:42	2024-06-26 17:32:44	171939436565L7.mp3	\N		1	2024-06-26 17:40:03	2024-06-26 17:40:03	35
3713	\N	\N	2	2	2024-06-26 17:32:52	2024-06-26 17:32:54	1719394375b2qV.mp3	\N		1	2024-06-26 17:40:03	2024-06-26 17:40:03	35
3714	\N	\N	2	1	2024-06-26 17:33:03	2024-06-26 17:33:04	1719394385Qw7y.mp3	\N		1	2024-06-26 17:40:03	2024-06-26 17:40:03	35
3715	\N	\N	2	2	2024-06-26 17:33:05	2024-06-26 17:33:07	1719394388aYOR.mp3	\N		1	2024-06-26 17:40:03	2024-06-26 17:40:03	35
3716	\N	\N	2	1	2024-06-26 17:33:09	2024-06-26 17:33:10	1719394391Vicf.mp3	\N		1	2024-06-26 17:40:03	2024-06-26 17:40:03	35
3717	\N	\N	2	2	2024-06-26 17:33:16	2024-06-26 17:33:18	17193943996JAn.mp3	\N		1	2024-06-26 17:40:03	2024-06-26 17:40:03	35
3718	\N	\N	2	2	2024-06-26 17:33:18	2024-06-26 17:33:20	1719394401Bp2n.mp3	\N		1	2024-06-26 17:40:03	2024-06-26 17:40:03	35
3719	\N	\N	2	2	2024-06-26 17:33:22	2024-06-26 17:33:24	1719394404toa6.mp3	\N		1	2024-06-26 17:40:03	2024-06-26 17:40:03	35
3720	\N	\N	2	2	2024-06-26 17:33:25	2024-06-26 17:33:27	17193944082Fx2.mp3	\N		1	2024-06-26 17:40:03	2024-06-26 17:40:03	35
3721	\N	\N	2	3	2024-06-26 17:33:28	2024-06-26 17:33:31	1719394411VzIz.mp3	\N		1	2024-06-26 17:40:03	2024-06-26 17:40:03	35
3722	\N	\N	2	2	2024-06-26 17:33:32	2024-06-26 17:33:34	1719394415Ocsr.mp3	\N		1	2024-06-26 17:40:03	2024-06-26 17:40:03	35
3723	\N	\N	2	2	2024-06-26 17:33:35	2024-06-26 17:33:37	1719394418UC6n.mp3	\N		1	2024-06-26 17:40:03	2024-06-26 17:40:03	35
3724	\N	\N	2	2	2024-06-26 17:33:38	2024-06-26 17:33:40	1719394420TT8c.mp3	\N		1	2024-06-26 17:40:03	2024-06-26 17:40:03	35
3725	\N	\N	2	3	2024-06-26 17:33:42	2024-06-26 17:33:45	1719394425Ykk0.mp3	\N		1	2024-06-26 17:40:03	2024-06-26 17:40:03	35
3726	\N	\N	2	2	2024-06-26 17:33:47	2024-06-26 17:33:49	1719394430tgIm.mp3	\N		1	2024-06-26 17:40:03	2024-06-26 17:40:03	35
3727	\N	\N	2	2	2024-06-26 17:33:50	2024-06-26 17:33:52	1719394433X3TF.mp3	\N		1	2024-06-26 17:40:03	2024-06-26 17:40:03	35
3728	\N	\N	2	2	2024-06-26 17:33:53	2024-06-26 17:33:55	1719394436Sk8A.mp3	\N		1	2024-06-26 17:40:03	2024-06-26 17:40:03	35
3729	\N	\N	2	1	2024-06-26 17:37:47	2024-06-26 17:37:48	1719394668bG6l.mp3	\N		1	2024-06-26 17:40:03	2024-06-26 17:40:03	35
3730	\N	\N	2	1	2024-06-26 17:37:49	2024-06-26 17:37:50	1719394671uFMJ.mp3	\N		1	2024-06-26 17:40:03	2024-06-26 17:40:03	35
3731	\N	\N	2	3	2024-06-26 17:37:51	2024-06-26 17:37:54	1719394674399l.mp3	\N		1	2024-06-26 17:40:03	2024-06-26 17:40:03	35
3732	\N	\N	2	2	2024-06-26 17:38:00	2024-06-26 17:38:02	1719394683aPNc.mp3	\N		1	2024-06-26 17:40:03	2024-06-26 17:40:03	35
3733	\N	\N	2	2	2024-06-26 17:38:03	2024-06-26 17:38:05	1719394685gCnM.mp3	\N		1	2024-06-26 17:40:03	2024-06-26 17:40:03	35
3734	\N	\N	2	2	2024-06-26 17:38:06	2024-06-26 17:38:08	1719394689mHlc.mp3	\N		1	2024-06-26 17:40:03	2024-06-26 17:40:03	35
3735	\N	\N	2	3	2024-06-26 17:38:11	2024-06-26 17:38:14	1719394695oQdM.mp3	\N		1	2024-06-26 17:40:03	2024-06-26 17:40:03	35
3736	\N	\N	2	3	2024-06-26 17:38:14	2024-06-26 17:38:17	1719394698dkS4.mp3	\N		1	2024-06-26 17:40:03	2024-06-26 17:40:03	35
3737	\N	\N	2	3	2024-06-26 17:52:54	2024-06-26 17:52:57	1719395578jiGX.mp3	\N		1	2024-06-26 18:00:02	2024-06-26 18:00:02	35
3738	\N	\N	2	2	2024-06-26 17:52:58	2024-06-26 17:53:00	17193955809svm.mp3	\N		1	2024-06-26 18:00:02	2024-06-26 18:00:02	35
3739	\N	\N	2	2	2024-06-26 17:53:04	2024-06-26 17:53:06	1719395587WnrL.mp3	\N		1	2024-06-26 18:00:02	2024-06-26 18:00:02	35
3740	\N	\N	2	2	2024-06-26 17:53:07	2024-06-26 17:53:09	1719395590fwck.mp3	\N		1	2024-06-26 18:00:02	2024-06-26 18:00:02	35
3741	\N	\N	2	2	2024-06-26 17:53:11	2024-06-26 17:53:13	1719395593lMmL.mp3	\N		1	2024-06-26 18:00:02	2024-06-26 18:00:02	35
3742	\N	\N	2	2	2024-06-26 17:53:21	2024-06-26 17:53:23	1719395603fXA9.mp3	\N		1	2024-06-26 18:00:02	2024-06-26 18:00:02	35
3743	\N	\N	2	2	2024-06-26 17:53:24	2024-06-26 17:53:26	1719395606Hczw.mp3	\N		1	2024-06-26 18:00:02	2024-06-26 18:00:02	35
3744	\N	\N	2	3	2024-06-26 18:11:13	2024-06-26 18:11:16	1719396677NYJc.mp3	\N		1	2024-06-26 18:20:02	2024-06-26 18:20:02	35
3745	\N	\N	2	3	2024-06-26 18:11:17	2024-06-26 18:11:20	1719396680lUFV.mp3	\N		1	2024-06-26 18:20:02	2024-06-26 18:20:02	35
3746	\N	\N	2	2	2024-06-26 18:11:29	2024-06-26 18:11:31	1719396691OZOa.mp3	\N		1	2024-06-26 18:20:02	2024-06-26 18:20:02	35
3747	\N	\N	2	1	2024-06-26 18:11:37	2024-06-26 18:11:38	17193966988lpB.mp3	\N		1	2024-06-26 18:20:02	2024-06-26 18:20:02	35
3748	\N	\N	2	3	2024-06-26 18:12:00	2024-06-26 18:12:03	1719396723J2bw.mp3	\N		1	2024-06-26 18:20:02	2024-06-26 18:20:02	35
3749	\N	\N	2	3	2024-06-26 18:12:11	2024-06-26 18:12:14	17193967341CjT.mp3	\N		1	2024-06-26 18:20:02	2024-06-26 18:20:02	35
3750	\N	\N	2	2	2024-06-26 18:12:33	2024-06-26 18:12:35	1719396755GvOm.mp3	\N		1	2024-06-26 18:20:02	2024-06-26 18:20:02	35
3751	\N	\N	2	1	2024-06-26 18:12:38	2024-06-26 18:12:39	1719396760tth9.mp3	\N		1	2024-06-26 18:20:02	2024-06-26 18:20:02	35
3752	\N	\N	2	1	2024-06-26 18:12:50	2024-06-26 18:12:51	171939677272Wd.mp3	\N		1	2024-06-26 18:20:02	2024-06-26 18:20:02	35
3753	\N	\N	2	2	2024-06-26 18:13:06	2024-06-26 18:13:08	1719396789UiGz.mp3	\N		1	2024-06-26 18:20:02	2024-06-26 18:20:02	35
3754	\N	\N	2	2	2024-06-26 18:13:20	2024-06-26 18:13:22	1719396803UpvF.mp3	\N		1	2024-06-26 18:20:02	2024-06-26 18:20:02	35
3755	\N	\N	2	2	2024-06-26 18:13:22	2024-06-26 18:13:24	1719396805mrhD.mp3	\N		1	2024-06-26 18:20:02	2024-06-26 18:20:02	35
3756	\N	\N	2	\N	2024-06-26 18:13:30	2024-06-26 18:13:30	1719396811EV29.mp3	\N		1	2024-06-26 18:20:02	2024-06-26 18:20:02	35
3757	\N	\N	2	\N	2024-06-26 18:13:31	2024-06-26 18:13:31	1719396812Diya.mp3	\N		1	2024-06-26 18:20:02	2024-06-26 18:20:02	35
3758	\N	\N	2	2	2024-06-26 18:13:32	2024-06-26 18:13:34	17193968140Rit.mp3	\N		1	2024-06-26 18:20:02	2024-06-26 18:20:02	35
3759	\N	\N	2	\N	2024-06-26 18:15:14	2024-06-26 18:15:14	1719396915uQWa.mp3	\N		1	2024-06-26 18:20:02	2024-06-26 18:20:02	35
3760	\N	\N	2	1	2024-06-26 18:15:15	2024-06-26 18:15:16	1719396917NnZn.mp3	\N		1	2024-06-26 18:20:02	2024-06-26 18:20:02	35
3761	\N	\N	2	2	2024-06-26 18:15:27	2024-06-26 18:15:29	1719396929aOg9.mp3	\N		1	2024-06-26 18:20:02	2024-06-26 18:20:02	35
3762	\N	\N	2	2	2024-06-26 18:15:39	2024-06-26 18:15:41	1719396942tnCJ.mp3	\N		1	2024-06-26 18:20:02	2024-06-26 18:20:02	35
3763	\N	\N	2	2	2024-06-26 18:15:53	2024-06-26 18:15:55	1719396955GO3l.mp3	\N		1	2024-06-26 18:20:02	2024-06-26 18:20:02	35
3764	\N	\N	2	2	2024-06-26 18:15:57	2024-06-26 18:15:59	1719396960Wic6.mp3	\N		1	2024-06-26 18:20:02	2024-06-26 18:20:02	35
3765	\N	\N	2	1	2024-06-26 18:16:01	2024-06-26 18:16:02	171939696202lF.mp3	\N		1	2024-06-26 18:20:02	2024-06-26 18:20:02	35
3766	\N	\N	2	2	2024-06-26 18:16:06	2024-06-26 18:16:08	1719396969uDUq.mp3	\N		1	2024-06-26 18:20:02	2024-06-26 18:20:02	35
3767	\N	\N	2	1	2024-06-26 18:16:09	2024-06-26 18:16:10	1719396971l2rg.mp3	\N		1	2024-06-26 18:20:02	2024-06-26 18:20:02	35
3768	\N	\N	2	2	2024-06-26 18:16:13	2024-06-26 18:16:15	171939697507XS.mp3	\N		1	2024-06-26 18:20:02	2024-06-26 18:20:02	35
3769	\N	\N	2	3	2024-06-26 18:16:21	2024-06-26 18:16:24	1719396985THdu.mp3	\N		1	2024-06-26 18:20:02	2024-06-26 18:20:02	35
3770	\N	\N	2	1	2024-06-26 18:16:27	2024-06-26 18:16:28	1719396989sWjV.mp3	\N		1	2024-06-26 18:20:02	2024-06-26 18:20:02	35
3771	\N	\N	2	1	2024-06-26 18:16:30	2024-06-26 18:16:31	1719396992OnRM.mp3	\N		1	2024-06-26 18:20:02	2024-06-26 18:20:02	35
3772	\N	\N	2	3	2024-06-26 18:16:44	2024-06-26 18:16:47	1719397008nROJ.mp3	\N		1	2024-06-26 18:20:02	2024-06-26 18:20:02	35
3773	\N	\N	2	1	2024-06-26 18:16:49	2024-06-26 18:16:50	1719397010UW5R.mp3	\N		1	2024-06-26 18:20:02	2024-06-26 18:20:02	35
3774	\N	\N	2	1	2024-06-26 18:16:56	2024-06-26 18:16:57	1719397018FM68.mp3	\N		1	2024-06-26 18:20:02	2024-06-26 18:20:02	35
3775	\N	\N	2	2	2024-06-26 18:16:58	2024-06-26 18:17:00	1719397021wv6E.mp3	\N		1	2024-06-26 18:20:02	2024-06-26 18:20:02	35
3776	\N	\N	2	1	2024-06-26 18:17:02	2024-06-26 18:17:03	1719397024wvMb.mp3	\N		1	2024-06-26 18:20:02	2024-06-26 18:20:02	35
3777	\N	\N	2	1	2024-06-26 18:17:05	2024-06-26 18:17:06	1719397026zZpy.mp3	\N		1	2024-06-26 18:20:02	2024-06-26 18:20:02	35
3778	\N	\N	2	2	2024-06-26 18:17:07	2024-06-26 18:17:09	1719397030xVpw.mp3	\N		1	2024-06-26 18:20:02	2024-06-26 18:20:02	35
3779	\N	\N	2	2	2024-06-26 18:17:10	2024-06-26 18:17:12	1719397033ssGE.mp3	\N		1	2024-06-26 18:20:02	2024-06-26 18:20:02	35
3780	\N	\N	2	2	2024-06-26 18:21:42	2024-06-26 18:21:44	1719397304p96J.mp3	\N		1	2024-06-26 18:30:02	2024-06-26 18:30:02	35
3781	\N	\N	2	1	2024-06-26 18:21:53	2024-06-26 18:21:54	1719397315Fnn2.mp3	\N		1	2024-06-26 18:30:02	2024-06-26 18:30:02	35
3782	\N	\N	2	1	2024-06-26 18:22:08	2024-06-26 18:22:09	1719397330u6L8.mp3	\N		1	2024-06-26 18:30:02	2024-06-26 18:30:02	35
3783	\N	\N	2	2	2024-06-26 18:22:10	2024-06-26 18:22:12	1719397332uG0O.mp3	\N		1	2024-06-26 18:30:02	2024-06-26 18:30:02	35
3784	\N	\N	2	1	2024-06-26 18:22:14	2024-06-26 18:22:15	1719397336U3C2.mp3	\N		1	2024-06-26 18:30:02	2024-06-26 18:30:02	35
3785	\N	\N	2	2	2024-06-26 18:22:16	2024-06-26 18:22:18	1719397339WwlM.mp3	\N		1	2024-06-26 18:30:02	2024-06-26 18:30:02	35
3786	\N	\N	2	2	2024-06-26 18:22:22	2024-06-26 18:22:24	1719397344U9tt.mp3	\N		1	2024-06-26 18:30:02	2024-06-26 18:30:02	35
3787	\N	\N	2	2	2024-06-26 18:22:24	2024-06-26 18:22:26	1719397346Z0wF.mp3	\N		1	2024-06-26 18:30:02	2024-06-26 18:30:02	35
3788	\N	\N	2	2	2024-06-26 18:22:29	2024-06-26 18:22:31	1719397351VmXV.mp3	\N		1	2024-06-26 18:30:02	2024-06-26 18:30:02	35
3789	\N	\N	2	1	2024-06-26 18:22:49	2024-06-26 18:22:50	1719397371YRVv.mp3	\N		1	2024-06-26 18:30:02	2024-06-26 18:30:02	35
3790	\N	\N	2	2	2024-06-26 18:22:51	2024-06-26 18:22:53	1719397373XMEH.mp3	\N		1	2024-06-26 18:30:02	2024-06-26 18:30:02	35
3791	\N	\N	2	1	2024-06-26 18:34:34	2024-06-26 18:34:35	1719398076foQH.mp3	\N		1	2024-06-26 18:40:02	2024-06-26 18:40:02	35
3792	\N	\N	2	1	2024-06-26 18:34:37	2024-06-26 18:34:38	17193980800lch.mp3	\N		1	2024-06-26 18:40:02	2024-06-26 18:40:02	35
3793	\N	\N	2	2	2024-06-26 18:34:39	2024-06-26 18:34:41	1719398082j97u.mp3	\N		1	2024-06-26 18:40:02	2024-06-26 18:40:02	35
3794	\N	\N	2	1	2024-06-26 18:34:47	2024-06-26 18:34:48	1719398089cDjw.mp3	\N		1	2024-06-26 18:40:02	2024-06-26 18:40:02	35
3795	\N	\N	2	3	2024-06-26 18:34:50	2024-06-26 18:34:53	1719398094XXAP.mp3	\N		1	2024-06-26 18:40:02	2024-06-26 18:40:02	35
3796	\N	\N	2	3	2024-06-26 18:34:55	2024-06-26 18:34:58	17193980981B8s.mp3	\N		1	2024-06-26 18:40:02	2024-06-26 18:40:02	35
3797	\N	\N	2	1	2024-06-26 18:34:59	2024-06-26 18:35:00	1719398101v2dO.mp3	\N		1	2024-06-26 18:40:02	2024-06-26 18:40:02	35
3798	\N	\N	2	1	2024-06-26 18:39:08	2024-06-26 18:39:09	1719398349wzfZ.mp3	\N		1	2024-06-26 18:40:02	2024-06-26 18:40:02	35
3799	\N	\N	2	3	2024-06-26 18:39:21	2024-06-26 18:39:24	17193983647u8m.mp3	\N		1	2024-06-26 18:40:02	2024-06-26 18:40:02	35
3800	\N	\N	2	1	2024-06-26 18:39:33	2024-06-26 18:39:34	1719398375F5X1.mp3	\N		1	2024-06-26 18:40:02	2024-06-26 18:40:02	35
3801	\N	\N	2	2	2024-06-26 18:39:36	2024-06-26 18:39:38	1719398378A2cy.mp3	\N		1	2024-06-26 18:40:02	2024-06-26 18:40:02	35
3802	\N	\N	2	1	2024-06-26 18:39:38	2024-06-26 18:39:39	1719398380wZkL.mp3	\N		1	2024-06-26 18:40:02	2024-06-26 18:40:02	35
3803	\N	\N	2	1	2024-06-26 18:39:42	2024-06-26 18:39:43	1719398384loSS.mp3	\N		1	2024-06-26 18:40:02	2024-06-26 18:40:02	35
3804	\N	\N	2	2	2024-06-26 18:39:44	2024-06-26 18:39:46	1719398387efg2.mp3	\N		1	2024-06-26 18:40:02	2024-06-26 18:40:02	35
3805	\N	\N	2	2	2024-06-26 18:39:55	2024-06-26 18:39:57	1719398398e4Cm.mp3	\N		1	2024-06-26 18:40:02	2024-06-26 18:40:02	35
3806	\N	\N	2	1	2024-06-26 18:39:58	2024-06-26 18:39:59	17193984003hlt.mp3	\N		1	2024-06-26 18:40:02	2024-06-26 18:40:02	35
3807	\N	\N	2	1	2024-06-26 18:40:03	2024-06-26 18:40:04	1719398404QbUZ.mp3	\N		1	2024-06-26 18:50:02	2024-06-26 18:50:02	35
3808	\N	\N	2	1	2024-06-26 18:40:05	2024-06-26 18:40:06	1719398407vahA.mp3	\N		1	2024-06-26 18:50:02	2024-06-26 18:50:02	35
3809	\N	\N	2	1	2024-06-26 18:40:31	2024-06-26 18:40:32	1719398434S8Eb.mp3	\N		1	2024-06-26 18:50:02	2024-06-26 18:50:02	35
3810	\N	\N	2	1	2024-06-26 18:40:43	2024-06-26 18:40:44	1719398445zqGT.mp3	\N		1	2024-06-26 18:50:02	2024-06-26 18:50:02	35
3811	\N	\N	2	2	2024-06-26 18:40:45	2024-06-26 18:40:47	1719398447JOp4.mp3	\N		1	2024-06-26 18:50:02	2024-06-26 18:50:02	35
3812	\N	\N	2	1	2024-06-26 18:40:49	2024-06-26 18:40:50	1719398451r7VB.mp3	\N		1	2024-06-26 18:50:02	2024-06-26 18:50:02	35
3813	\N	\N	2	2	2024-06-26 18:40:51	2024-06-26 18:40:53	1719398454C1xk.mp3	\N		1	2024-06-26 18:50:02	2024-06-26 18:50:02	35
3814	\N	\N	2	1	2024-06-26 18:40:55	2024-06-26 18:40:56	1719398456bzys.mp3	\N		1	2024-06-26 18:50:02	2024-06-26 18:50:02	35
3815	\N	\N	2	1	2024-06-26 18:41:00	2024-06-26 18:41:01	1719398461yqWL.mp3	\N		1	2024-06-26 18:50:02	2024-06-26 18:50:02	35
3816	\N	\N	2	1	2024-06-26 18:41:05	2024-06-26 18:41:06	1719398467JkaU.mp3	\N		1	2024-06-26 18:50:02	2024-06-26 18:50:02	35
3817	\N	\N	2	2	2024-06-26 18:41:08	2024-06-26 18:41:10	1719398470Gz4c.mp3	\N		1	2024-06-26 18:50:02	2024-06-26 18:50:02	35
3818	\N	\N	2	1	2024-06-26 18:41:13	2024-06-26 18:41:14	171939847546Vv.mp3	\N		1	2024-06-26 18:50:02	2024-06-26 18:50:02	35
3819	\N	\N	2	1	2024-06-26 18:41:16	2024-06-26 18:41:17	1719398477TUQ3.mp3	\N		1	2024-06-26 18:50:02	2024-06-26 18:50:02	35
3820	\N	\N	2	2	2024-06-26 18:41:32	2024-06-26 18:41:34	1719398494qSV5.mp3	\N		1	2024-06-26 18:50:02	2024-06-26 18:50:02	35
3821	\N	\N	2	1	2024-06-26 18:41:35	2024-06-26 18:41:36	1719398498adqA.mp3	\N		1	2024-06-26 18:50:02	2024-06-26 18:50:02	35
3822	\N	\N	2	2	2024-06-26 18:41:41	2024-06-26 18:41:43	1719398503TLe2.mp3	\N		1	2024-06-26 18:50:02	2024-06-26 18:50:02	35
3823	\N	\N	2	1	2024-06-26 18:41:43	2024-06-26 18:41:44	1719398505Xanr.mp3	\N		1	2024-06-26 18:50:02	2024-06-26 18:50:02	35
3824	\N	\N	2	1	2024-06-26 18:41:45	2024-06-26 18:41:46	1719398507GNrq.mp3	\N		1	2024-06-26 18:50:02	2024-06-26 18:50:02	35
3825	\N	\N	2	1	2024-06-26 18:41:47	2024-06-26 18:41:48	1719398508CFbG.mp3	\N		1	2024-06-26 18:50:02	2024-06-26 18:50:02	35
3826	\N	\N	2	1	2024-06-26 18:41:49	2024-06-26 18:41:50	1719398510UvZ7.mp3	\N		1	2024-06-26 18:50:02	2024-06-26 18:50:02	35
3827	\N	\N	2	2	2024-06-26 18:41:53	2024-06-26 18:41:55	1719398516XEw2.mp3	\N		1	2024-06-26 18:50:02	2024-06-26 18:50:02	35
3828	\N	\N	2	1	2024-06-26 18:41:56	2024-06-26 18:41:57	1719398518Rl3e.mp3	\N		1	2024-06-26 18:50:02	2024-06-26 18:50:02	35
3829	\N	\N	2	2	2024-06-26 18:42:01	2024-06-26 18:42:03	1719398523YhOS.mp3	\N		1	2024-06-26 18:50:02	2024-06-26 18:50:02	35
3830	\N	\N	2	2	2024-06-26 18:42:04	2024-06-26 18:42:06	1719398526htop.mp3	\N		1	2024-06-26 18:50:02	2024-06-26 18:50:02	35
3831	\N	\N	2	1	2024-06-26 18:50:40	2024-06-26 18:50:41	1719399042ENTf.mp3	\N		1	2024-06-26 19:00:03	2024-06-26 19:00:03	35
3832	\N	\N	2	2	2024-06-26 18:50:48	2024-06-26 18:50:50	1719399050Ez9g.mp3	\N		1	2024-06-26 19:00:03	2024-06-26 19:00:03	35
3833	\N	\N	2	2	2024-06-26 18:50:56	2024-06-26 18:50:58	1719399059daqj.mp3	\N		1	2024-06-26 19:00:03	2024-06-26 19:00:03	35
3834	\N	\N	2	1	2024-06-26 18:51:07	2024-06-26 18:51:08	17193990696vxd.mp3	\N		1	2024-06-26 19:00:03	2024-06-26 19:00:03	35
3835	\N	\N	2	2	2024-06-26 18:51:09	2024-06-26 18:51:11	1719399072eJXi.mp3	\N		1	2024-06-26 19:00:03	2024-06-26 19:00:03	35
3836	\N	\N	2	3	2024-06-26 18:51:14	2024-06-26 18:51:17	1719399078WApA.mp3	\N		1	2024-06-26 19:00:03	2024-06-26 19:00:03	35
3837	\N	\N	2	2	2024-06-26 18:51:22	2024-06-26 18:51:24	171939908483oy.mp3	\N		1	2024-06-26 19:00:03	2024-06-26 19:00:03	35
3838	\N	\N	2	1	2024-06-26 18:51:25	2024-06-26 18:51:26	1719399087l2Nq.mp3	\N		1	2024-06-26 19:00:03	2024-06-26 19:00:03	35
3839	\N	\N	2	1	2024-06-26 18:51:33	2024-06-26 18:51:34	1719399095DRCH.mp3	\N		1	2024-06-26 19:00:03	2024-06-26 19:00:03	35
3840	\N	\N	2	1	2024-06-26 18:51:36	2024-06-26 18:51:37	1719399098dE5F.mp3	\N		1	2024-06-26 19:00:03	2024-06-26 19:00:03	35
3841	\N	\N	2	1	2024-06-26 18:51:39	2024-06-26 18:51:40	1719399101iy0k.mp3	\N		1	2024-06-26 19:00:03	2024-06-26 19:00:03	35
3842	\N	\N	2	1	2024-06-26 18:51:41	2024-06-26 18:51:42	17193991034Utw.mp3	\N		1	2024-06-26 19:00:03	2024-06-26 19:00:03	35
3843	\N	\N	2	1	2024-06-26 18:52:39	2024-06-26 18:52:40	17193991617XrW.mp3	\N		1	2024-06-26 19:00:03	2024-06-26 19:00:03	35
3844	\N	\N	2	2	2024-06-26 18:52:49	2024-06-26 18:52:51	1719399171aMlL.mp3	\N		1	2024-06-26 19:00:03	2024-06-26 19:00:03	35
3845	\N	\N	2	1	2024-06-26 18:52:54	2024-06-26 18:52:55	1719399175cAbN.mp3	\N		1	2024-06-26 19:00:03	2024-06-26 19:00:03	35
3846	\N	\N	2	1	2024-06-26 18:52:56	2024-06-26 18:52:57	1719399177me5q.mp3	\N		1	2024-06-26 19:00:03	2024-06-26 19:00:03	35
3847	\N	\N	2	2	2024-06-26 18:53:04	2024-06-26 18:53:06	17193991862xwV.mp3	\N		1	2024-06-26 19:00:03	2024-06-26 19:00:03	35
3848	\N	\N	2	1	2024-06-26 18:53:06	2024-06-26 18:53:07	1719399189BaQU.mp3	\N		1	2024-06-26 19:00:03	2024-06-26 19:00:03	35
3849	\N	\N	2	2	2024-06-26 18:55:00	2024-06-26 18:55:02	1719399302NDot.mp3	\N		1	2024-06-26 19:00:03	2024-06-26 19:00:03	35
3850	\N	\N	2	1	2024-06-26 18:55:03	2024-06-26 18:55:04	1719399305bQPu.mp3	\N		1	2024-06-26 19:00:03	2024-06-26 19:00:03	35
3851	\N	\N	2	1	2024-06-26 18:55:05	2024-06-26 18:55:06	1719399307TP6B.mp3	\N		1	2024-06-26 19:00:03	2024-06-26 19:00:03	35
3852	\N	\N	2	1	2024-06-26 19:08:41	2024-06-26 19:08:42	1719400123ydJl.mp3	\N		1	2024-06-26 19:10:02	2024-06-26 19:10:02	35
3853	\N	\N	2	1	2024-06-26 19:08:48	2024-06-26 19:08:49	1719400130IIdY.mp3	\N		1	2024-06-26 19:10:02	2024-06-26 19:10:02	35
3854	\N	\N	2	1	2024-06-26 19:09:00	2024-06-26 19:09:01	17194001420g0b.mp3	\N		1	2024-06-26 19:10:02	2024-06-26 19:10:02	35
3855	\N	\N	2	2	2024-06-26 19:09:09	2024-06-26 19:09:11	1719400152jGQa.mp3	\N		1	2024-06-26 19:10:02	2024-06-26 19:10:02	35
3856	\N	\N	2	1	2024-06-26 19:09:20	2024-06-26 19:09:21	1719400162BqMr.mp3	\N		1	2024-06-26 19:10:02	2024-06-26 19:10:02	35
3857	\N	\N	2	1	2024-06-26 19:09:23	2024-06-26 19:09:24	17194001651jNr.mp3	\N		1	2024-06-26 19:10:02	2024-06-26 19:10:02	35
3858	\N	\N	2	2	2024-06-26 19:09:36	2024-06-26 19:09:38	1719400178pt27.mp3	\N		1	2024-06-26 19:10:02	2024-06-26 19:10:02	35
3859	\N	\N	2	2	2024-06-26 19:09:39	2024-06-26 19:09:41	1719400181h9o4.mp3	\N		1	2024-06-26 19:10:02	2024-06-26 19:10:02	35
3860	\N	\N	2	1	2024-06-26 19:09:42	2024-06-26 19:09:43	1719400184nBSn.mp3	\N		1	2024-06-26 19:10:02	2024-06-26 19:10:02	35
3861	\N	\N	2	1	2024-06-26 19:09:45	2024-06-26 19:09:46	17194001875GoS.mp3	\N		1	2024-06-26 19:10:02	2024-06-26 19:10:02	35
3862	\N	\N	2	2	2024-06-28 17:37:41	2024-06-28 17:37:43	1719567464SXeJ.mp3	\N		1	2024-06-28 17:40:02	2024-06-28 17:40:02	35
3863	\N	\N	2	2	2024-06-28 17:37:46	2024-06-28 17:37:48	1719567469Re2Y.mp3	\N		1	2024-06-28 17:40:02	2024-06-28 17:40:02	35
3864	\N	\N	2	3	2024-06-28 17:37:54	2024-06-28 17:37:57	1719567477t7km.mp3	\N		1	2024-06-28 17:40:02	2024-06-28 17:40:02	35
3865	\N	\N	2	1	2024-06-28 17:38:01	2024-06-28 17:38:02	1719567482gtxy.mp3	\N		1	2024-06-28 17:40:02	2024-06-28 17:40:02	35
3866	\N	\N	2	1	2024-06-28 17:38:04	2024-06-28 17:38:05	1719567486xNtB.mp3	\N		1	2024-06-28 17:40:02	2024-06-28 17:40:02	35
3867	\N	\N	2	1	2024-06-28 17:38:30	2024-06-28 17:38:31	1719567512FbRT.mp3	\N		1	2024-06-28 17:40:02	2024-06-28 17:40:02	35
3868	\N	\N	2	1	2024-06-28 17:39:30	2024-06-28 17:39:31	1719567571jqKU.mp3	\N		1	2024-06-28 17:40:02	2024-06-28 17:40:02	35
3869	\N	\N	2	3	2024-06-28 17:39:39	2024-06-28 17:39:42	1719567583M4mV.mp3	\N		1	2024-06-28 17:40:02	2024-06-28 17:40:02	35
3870	\N	\N	2	1	2024-06-28 17:39:46	2024-06-28 17:39:47	1719567588y5RN.mp3	\N		1	2024-06-28 17:40:02	2024-06-28 17:40:02	35
3871	\N	\N	2	2	2024-06-28 17:39:49	2024-06-28 17:39:51	1719567592VWOj.mp3	\N		1	2024-06-28 17:40:02	2024-06-28 17:40:02	35
3872	\N	\N	2	1	2024-06-28 17:40:32	2024-06-28 17:40:33	1719567633vEZn.mp3	\N		1	2024-06-28 17:50:02	2024-06-28 17:50:02	35
3873	\N	\N	2	2	2024-06-28 17:40:42	2024-06-28 17:40:44	1719567645MPce.mp3	\N		1	2024-06-28 17:50:02	2024-06-28 17:50:02	35
3874	\N	\N	2	2	2024-06-28 17:41:06	2024-06-28 17:41:08	1719567669wp6s.mp3	\N		1	2024-06-28 17:50:02	2024-06-28 17:50:02	35
3875	\N	\N	2	2	2024-06-28 17:41:09	2024-06-28 17:41:11	1719567673XHu7.mp3	\N		1	2024-06-28 17:50:02	2024-06-28 17:50:02	35
3876	\N	\N	2	1	2024-06-28 17:41:14	2024-06-28 17:41:15	1719567676PdGI.mp3	\N		1	2024-06-28 17:50:02	2024-06-28 17:50:02	35
3877	\N	\N	2	13	2024-06-28 17:44:24	2024-06-28 17:44:37	1719567878L2gU.mp3	\N		1	2024-06-28 17:50:02	2024-06-28 17:50:02	35
3878	\N	\N	2	7	2024-06-28 17:44:47	2024-06-28 17:44:54	1719567895fJJQ.mp3	\N		1	2024-06-28 17:50:02	2024-06-28 17:50:02	35
3879	\N	\N	2	1	2024-06-28 17:44:55	2024-06-28 17:44:56	1719567896Dgtu.mp3	\N		1	2024-06-28 17:50:02	2024-06-28 17:50:02	35
3880	\N	\N	2	1	2024-06-28 18:31:28	2024-06-28 18:31:29	17195706902HKo.mp3	\N		1	2024-06-28 18:40:02	2024-06-28 18:40:02	35
3881	\N	\N	2	3	2024-06-28 18:32:11	2024-06-28 18:32:14	1719570735LUYx.mp3	\N		1	2024-06-28 18:40:02	2024-06-28 18:40:02	35
3882	\N	\N	2	\N	2024-06-29 13:38:38	2024-06-29 13:38:38	1719639519OBQH.mp3	\N		1	2024-06-29 13:40:02	2024-06-29 13:40:02	35
3883	\N	\N	2	\N	2024-06-29 13:38:41	2024-06-29 13:38:41	1719639522tPiR.mp3	\N		1	2024-06-29 13:40:02	2024-06-29 13:40:02	35
3884	\N	\N	2	1	2024-06-29 13:38:43	2024-06-29 13:38:44	1719639525RgNl.mp3	\N		1	2024-06-29 13:40:02	2024-06-29 13:40:02	35
3885	\N	\N	2	6	2024-06-29 13:42:12	2024-06-29 13:42:18	17196397398EbM.mp3	\N		1	2024-06-29 13:50:02	2024-06-29 13:50:02	35
3886	\N	\N	2	9	2024-06-29 15:02:31	2024-06-29 15:02:40	1719644560XeK6.mp3	\N		1	2024-06-29 15:10:03	2024-06-29 15:10:03	35
3887	\N	\N	2	4	2024-06-29 15:02:44	2024-06-29 15:02:48	1719644568pLvA.mp3	\N		1	2024-06-29 15:10:03	2024-06-29 15:10:03	35
3888	\N	\N	2	4	2024-06-29 15:06:26	2024-06-29 15:06:30	17196447915qKi.mp3	\N		1	2024-06-29 15:10:03	2024-06-29 15:10:03	35
3889	\N	\N	2	2	2024-06-29 15:06:49	2024-06-29 15:06:51	171964481289Hb.mp3	\N		1	2024-06-29 15:10:03	2024-06-29 15:10:03	35
3890	\N	\N	2	1	2024-06-29 15:06:53	2024-06-29 15:06:54	1719644814RIFY.mp3	\N		1	2024-06-29 15:10:03	2024-06-29 15:10:03	35
3891	\N	\N	2	2	2024-06-29 15:06:55	2024-06-29 15:06:57	1719644818k0GZ.mp3	\N		1	2024-06-29 15:10:03	2024-06-29 15:10:03	35
3892	\N	\N	2	2	2024-06-29 15:07:00	2024-06-29 15:07:02	1719644823rhts.mp3	\N		1	2024-06-29 15:10:03	2024-06-29 15:10:03	35
3893	\N	\N	2	2	2024-06-29 15:07:07	2024-06-29 15:07:09	1719644829D55W.mp3	\N		1	2024-06-29 15:10:03	2024-06-29 15:10:03	35
3894	\N	\N	2	1	2024-06-29 15:07:12	2024-06-29 15:07:13	1719644834NdaL.mp3	\N		1	2024-06-29 15:10:03	2024-06-29 15:10:03	35
3895	\N	\N	2	4	2024-06-29 15:07:14	2024-06-29 15:07:18	1719644838kJ6S.mp3	\N		1	2024-06-29 15:10:03	2024-06-29 15:10:03	35
3896	\N	\N	2	2	2024-06-29 15:07:19	2024-06-29 15:07:21	1719644842yv3n.mp3	\N		1	2024-06-29 15:10:03	2024-06-29 15:10:03	35
3897	\N	\N	2	19	2024-06-29 15:07:23	2024-06-29 15:07:42	1719644863kf2R.mp3	\N		1	2024-06-29 15:10:03	2024-06-29 15:10:03	35
3898	\N	\N	2	1	2024-06-29 15:07:43	2024-06-29 15:07:44	17196448650mDN.mp3	\N		1	2024-06-29 15:10:03	2024-06-29 15:10:03	35
3899	\N	\N	2	2	2024-06-29 15:07:47	2024-06-29 15:07:49	17196448709zbN.mp3	\N		1	2024-06-29 15:10:03	2024-06-29 15:10:03	35
3900	\N	\N	2	1	2024-06-29 15:07:51	2024-06-29 15:07:52	1719644873j0t7.mp3	\N		1	2024-06-29 15:10:03	2024-06-29 15:10:03	35
3901	\N	\N	2	7	2024-06-29 15:07:55	2024-06-29 15:08:02	1719644883Vq9I.mp3	\N		1	2024-06-29 15:10:03	2024-06-29 15:10:03	35
3902	\N	\N	2	\N	2024-06-29 15:08:06	2024-06-29 15:08:06	1719644886baNf.mp3	\N		1	2024-06-29 15:10:03	2024-06-29 15:10:03	35
3903	\N	\N	2	\N	2024-06-29 15:08:06	2024-06-29 15:08:06	1719644886ESBl.mp3	\N		1	2024-06-29 15:10:03	2024-06-29 15:10:03	35
3904	\N	\N	2	\N	2024-06-29 15:08:27	2024-06-29 15:08:27	1719644907sVxY.mp3	\N		1	2024-06-29 15:10:03	2024-06-29 15:10:03	35
3905	\N	\N	2	1	2024-06-29 15:12:00	2024-06-29 15:12:01	17196451228OqK.mp3	\N		1	2024-06-29 15:20:02	2024-06-29 15:20:02	35
3906	\N	\N	2	5	2024-06-29 15:43:59	2024-06-29 15:44:04	17196470450y8r.mp3	\N		1	2024-06-29 15:50:02	2024-06-29 15:50:02	35
3907	\N	\N	2	2	2024-06-29 16:17:41	2024-06-29 16:17:43	1719649064QdDw.mp3	\N		1	2024-06-29 16:20:02	2024-06-29 16:20:02	35
3908	\N	\N	2	3	2024-06-29 19:07:48	2024-06-29 19:07:51	1719659272bpnn.mp3	\N		1	2024-06-29 19:10:03	2024-06-29 19:10:03	35
3909	\N	\N	2	2	2024-06-29 19:07:54	2024-06-29 19:07:56	17196592775D9B.mp3	\N		1	2024-06-29 19:10:03	2024-06-29 19:10:03	35
3910	\N	\N	2	2	2024-06-29 19:08:26	2024-06-29 19:08:28	1719659310i1dE.mp3	\N		1	2024-06-29 19:10:03	2024-06-29 19:10:03	35
3911	\N	\N	2	1	2024-06-29 19:09:58	2024-06-29 19:09:59	1719659400iyIG.mp3	\N		1	2024-06-29 19:10:03	2024-06-29 19:10:03	35
3912	\N	\N	2	300627	2024-06-26 12:17:48	2024-06-29 23:48:15	1719676097fHVZ.mp3	\N		1	2024-06-29 23:50:02	2024-06-29 23:50:02	35
3913	\N	\N	2	\N	2024-07-08 11:09:00	2024-07-08 11:09:00	1720408141XBhm.mp3	\N		1	2024-07-08 11:10:02	2024-07-08 11:10:02	35
3914	\N	\N	2	\N	2024-07-08 11:09:02	2024-07-08 11:09:02	1720408143pDsY.mp3	\N		1	2024-07-08 11:10:02	2024-07-08 11:10:02	35
3915	\N	\N	2	\N	2024-07-08 11:09:03	2024-07-08 11:09:03	1720408145ldc9.mp3	\N		1	2024-07-08 11:10:02	2024-07-08 11:10:02	35
3916	\N	\N	2	\N	2024-07-08 11:09:05	2024-07-08 11:09:05	1720408146co8R.mp3	\N		1	2024-07-08 11:10:02	2024-07-08 11:10:02	35
3917	\N	\N	2	2	2024-07-08 11:14:04	2024-07-08 11:14:06	1720408446UPFY.mp3	\N		1	2024-07-08 11:20:02	2024-07-08 11:20:02	35
3918	\N	\N	2	1	2024-07-08 11:14:32	2024-07-08 11:14:33	1720408473aVXD.mp3	\N		1	2024-07-08 11:20:02	2024-07-08 11:20:02	35
3919	\N	\N	2	1	2024-07-08 11:16:12	2024-07-08 11:16:13	1720408575ipM3.mp3	\N		1	2024-07-08 11:20:02	2024-07-08 11:20:02	35
3920	\N	\N	2	\N	2024-07-08 11:16:22	2024-07-08 11:16:22	1720408583hMZF.mp3	\N		1	2024-07-08 11:20:02	2024-07-08 11:20:02	35
3921	\N	\N	2	1	2024-07-08 11:16:54	2024-07-08 11:16:55	1720408616W5b9.mp3	\N		1	2024-07-08 11:20:02	2024-07-08 11:20:02	35
3922	\N	\N	2	1	2024-07-08 11:17:21	2024-07-08 11:17:22	1720408642hCxT.mp3	\N		1	2024-07-08 11:20:02	2024-07-08 11:20:02	35
3923	\N	\N	2	1	2024-07-08 11:17:42	2024-07-08 11:17:43	1720408663x99F.mp3	\N		1	2024-07-08 11:20:02	2024-07-08 11:20:02	35
3924	\N	\N	2	\N	2024-07-08 11:17:51	2024-07-08 11:17:51	1720408671CvIb.mp3	\N		1	2024-07-08 11:20:02	2024-07-08 11:20:02	35
3925	\N	\N	2	1	2024-07-08 11:18:03	2024-07-08 11:18:04	17204086850A9o.mp3	\N		1	2024-07-08 11:20:02	2024-07-08 11:20:02	35
\.


--
-- Data for Name: service_accounts; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.service_accounts (id, name, role, api_key_hash, api_key_prefix, project_id, hw_fingerprint, fingerprint_locked_at, enabled, last_used_at, last_used_ip, created_at, updated_at, deleted_at) FROM stdin;
1	smoke_edge_1776127544	edge_gateway	scrypt:32768:8:1$fXdvy97OHEkBuZpP$4c16aaf2ba85726ce05ecb4c0131b2232f7cd5f071cc721d8d6740fee56fd2dcb1afd4ebcf7ddbf469a300f2bc0c35da2a12e266d38a4e49484fc8a926602e39	sk_live_	\N	f2a555c477bda4bf899b973bed77541e4dcdc0b8810ed3708684207dad2d3baf	2026-04-14 08:45:44.177628	t	2026-04-14 08:45:44.182181	127.0.0.1	2026-04-14 08:45:44.100489	2026-04-14 08:45:44.183423	\N
2	smoke_edge_1776127600	edge_gateway	scrypt:32768:8:1$mBKQSG3lLWn6A7Vz$0e10265f994ee341a68dce892a82d2cd2532e3c947005297f5e3ebf6a65ec4ea03935e25e9c9ea03a1c178a9a04da4ba9128c5f1d4278a920e673452551d213a	sk_live_	\N	\N	\N	t	2026-04-14 08:46:41.080123	127.0.0.1	2026-04-14 08:46:40.953778	2026-04-14 08:46:41.080887	\N
4	edge_smoke_persistent	edge_gateway	scrypt:32768:8:1$Mm7d20PMNaYkDwan$0849f6852c074050801b6ac5d7dc4e09b36d64d436142eacac3b9941496e97dad8e09df5ad938ba523be8cbacf14eec97008e4464b8d619e46863b4643f472cb	sk_live_	1	\N	\N	t	2026-04-14 13:23:50.56009	127.0.0.1	2026-04-14 08:50:44.072165	2026-04-14 13:56:37.94633	\N
3	smoke_edge_1776127656	edge_gateway	scrypt:32768:8:1$m33JRztlmEdYiw0C$70047e6796fb4466652cba9fc48ca98bf056a45a1c7e6f229684a48e09a0f58b63765f0ddc0ba8f5db6cf2422c192c1c2db596e53f49af6ba32f2303b117066e	sk_live_	\N	f2a555c477bda4bf899b973bed77541e4dcdc0b8810ed3708684207dad2d3baf	2026-04-14 08:47:37.127181	t	2026-04-14 08:47:37.129516	127.0.0.1	2026-04-14 08:47:36.94371	2026-04-14 08:47:37.130459	\N
5	smoke_1776146239	edge_gateway	scrypt:32768:8:1$S2CNJZdG7xrZklb3$a5aa20658c269680fde837cdfb4bfded77fbdfb6d6aa023fe2c24d767e9b73b43aee7d7b5e70b44799d1ffaa5a6f0d4dc340cdda978c556523b0178b90ff0901	sk_live_	1	smoke-edge-fp-1234567890123456789012345678901234	2026-04-14 18:53:02.171678	t	2026-04-15 12:11:21.838069	127.0.0.1	2026-04-14 13:57:19.389697	2026-04-15 12:11:21.838841	\N
\.


--
-- Data for Name: systems; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.systems (id, project_id, name, code, is_fire_system, spectrum_type, spectrum, sort_order, tag, status, is_online, created_at, updated_at, deleted_at) FROM stdin;
1	1	虹桥会展消防救援对讲系统	XT0001	t	3		50		1	f	2022-03-18 03:18:37	2024-05-28 22:00:03	\N
2	1	虹桥会展物业对讲系统	XT0002	f	4		50		1	f	2022-03-18 03:18:37	2024-05-28 22:00:03	\N
3	2	翔殷路调度对讲系统	XT0003	f	2		50		1	f	2022-03-18 03:18:37	2024-05-28 22:00:03	\N
4	2	翔殷路消防救援对讲系统	XT0004	t	3		50		1	f	2022-03-18 03:18:37	2024-05-28 22:00:03	\N
5	3	文华东方酒店管理对讲系统	XT0005	f	4		50		1	f	2022-03-18 03:18:37	2024-05-28 22:00:03	\N
6	6	中芯南方ERC环安对讲系统	XT0006	f	4		50		1	f	2022-03-18 03:18:37	2024-05-28 22:00:03	\N
9	5	浦东博物馆物业安保对讲系统	XT0009	f	4		50		1	f	2022-03-18 03:18:37	2024-05-28 22:00:03	\N
10	5	浦东博物馆消防救援对讲系统	XT0010	t	3		50		1	f	2022-03-18 03:18:37	2024-05-28 22:00:03	\N
80	1	虹桥会展消防救援对讲系统	ff0a9c3310d246d2ab6c0fe233b87353	t	3	350M	50		1	f	2022-09-13 09:20:34	2024-05-28 22:00:03	\N
94	17	上海港国际客运中心	14d22fa6c13e4ee2afcf5bd090c650a3	f	4	400M	50		1	f	2022-10-31 06:55:24	2024-05-28 22:00:03	\N
101	19	海外演示系统	8ed4da6bf7d644458e1617a862efe59b	t	1	88M	50		1	f	2023-01-11 05:55:37	2024-05-28 22:00:03	\N
103	25	消防救援系统	1952b60d285a49e7b3e2334bb2f8059a	t	3	350M	50		1	f	2023-06-26 09:37:13	2024-05-28 22:00:03	\N
433	35	办公室平台	19296d3930184cadbc9c9280944bfecb	f	4	400M	50		1	f	2023-09-11 15:33:48	2024-07-22 14:18:20	\N
434	35	hangzhousiji	6b4713b9a158437b8bde9e4791249ecd	f	4	400M	50		1	f	2024-04-22 09:10:02	2024-05-28 22:00:03	\N
\.


--
-- Data for Name: talkie_reports; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.talkie_reports (id, device_id, device_code, project_id, battery, lng, lat, reported_at, raw, created_at) FROM stdin;
1	\N	TALKIE-SMOKE-1	\N	85	108.94	34.34	2024-04-14 14:20:00	{"device_code": "TALKIE-SMOKE-1", "battery": 85, "lng": 108.94, "lat": 34.34, "reported_at": 1713075600}	2026-04-14 13:48:18.08868
2	10834	SMOKE-DRV-1776151807	1	85	108.9398	34.3416	2026-04-14 15:30:07	{"devCode": "SMOKE-DRV-1776151807", "battery": 85, "lng": 108.9398, "lat": 34.3416, "reportTime": 1776151807}	2026-04-14 15:30:07.641479
\.


--
-- Data for Name: user_login_logs; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.user_login_logs (id, user_id, ip, platform, client, type, created_at) FROM stdin;
1	1	127.0.0.1	web	curl/8.7.1	login	2026-04-12 20:34:30.728334
2	1	127.0.0.1	web	curl/8.7.1	login	2026-04-12 20:35:22.234521
3	1	127.0.0.1	web	curl/8.7.1	login	2026-04-12 20:37:15.925656
4	1	127.0.0.1	web	curl/8.7.1	login	2026-04-12 21:34:18.147383
5	1	127.0.0.1	web	curl/8.7.1	login	2026-04-12 21:36:39.315146
6	1	127.0.0.1	web	curl/8.7.1	login	2026-04-12 21:37:22.296036
7	1	127.0.0.1	web	curl/8.7.1	login	2026-04-12 21:38:19.323259
8	1	127.0.0.1	web	curl/8.7.1	login	2026-04-12 21:38:58.27698
9	1	127.0.0.1	web	curl/8.7.1	login	2026-04-12 21:47:14.704552
10	1	127.0.0.1	web	curl/8.7.1	login	2026-04-12 22:21:20.122182
11	1	127.0.0.1	web	curl/8.7.1	login	2026-04-12 22:25:03.737946
12	1	127.0.0.1	web	curl/8.7.1	login	2026-04-12 22:25:36.026551
13	1	127.0.0.1	web	curl/8.7.1	login	2026-04-13 21:17:23.821814
14	1	127.0.0.1	web	curl/8.7.1	login	2026-04-13 21:19:27.418898
15	1	127.0.0.1	web	curl/8.7.1	login	2026-04-13 21:19:41.154975
16	1	127.0.0.1	web	curl/8.7.1	login	2026-04-13 21:23:16.306801
17	1	127.0.0.1	web	curl/8.7.1	login	2026-04-13 21:25:18.52564
18	1	127.0.0.1	web	curl/8.7.1	login	2026-04-13 21:25:49.274021
19	\N	127.0.0.1	web	curl/8.7.1	login	2026-04-13 21:26:53.698881
20	1	127.0.0.1	web	curl/8.7.1	login	2026-04-13 21:38:30.051442
21	1	127.0.0.1	web	curl/8.7.1	login	2026-04-13 21:41:45.391269
22	1	127.0.0.1	web	curl/8.7.1	login	2026-04-13 21:43:05.586223
23	1	127.0.0.1	web	curl/8.7.1	login	2026-04-13 21:47:49.579099
24	1	127.0.0.1	web	curl/8.7.1	login	2026-04-13 22:03:55.365677
25	1	127.0.0.1	web	curl/8.7.1	login	2026-04-13 22:05:38.658299
26	1	127.0.0.1	web	curl/8.7.1	login	2026-04-13 22:07:27.975319
27	1	127.0.0.1	web	curl/8.7.1	login	2026-04-13 22:08:58.114237
28	1	127.0.0.1	web	curl/8.7.1	login	2026-04-13 22:09:36.228893
29	1	127.0.0.1	web	curl/8.7.1	login	2026-04-13 22:09:47.577963
30	1	127.0.0.1	web	curl/8.7.1	login	2026-04-13 22:36:13.562126
31	1	127.0.0.1	web	curl/8.7.1	login	2026-04-13 23:07:57.226354
32	1	127.0.0.1	web	curl/8.7.1	login	2026-04-13 23:57:51.458796
33	1	127.0.0.1	web	curl/8.7.1	login	2026-04-14 00:01:56.618647
34	1	127.0.0.1	web	curl/8.7.1	login	2026-04-14 08:44:57.272961
35	1	127.0.0.1	web	python-requests/2.33.1	login	2026-04-14 08:45:44.032186
36	1	127.0.0.1	web	python-requests/2.33.1	login	2026-04-14 08:46:40.887897
37	1	127.0.0.1	web	python-requests/2.33.1	login	2026-04-14 08:47:36.875452
38	1	127.0.0.1	web	python-requests/2.33.1	login	2026-04-14 08:50:44.002749
39	1	127.0.0.1	web	python-requests/2.33.1	login	2026-04-14 08:52:36.451366
40	1	127.0.0.1	web	python-requests/2.33.1	login	2026-04-14 09:13:20.500152
41	1	127.0.0.1	web	python-requests/2.33.1	login	2026-04-14 11:13:20.616581
42	1	127.0.0.1	web	python-requests/2.33.1	login	2026-04-14 11:13:44.3846
43	1	127.0.0.1	web	python-requests/2.33.1	login	2026-04-14 11:19:16.489036
44	1	127.0.0.1	web	curl/8.7.1	login	2026-04-14 11:32:02.424021
45	1	127.0.0.1	web	python-requests/2.33.1	login	2026-04-14 12:36:06.335188
46	1	127.0.0.1	web	curl/8.7.1	login	2026-04-14 13:16:31.681381
47	1	127.0.0.1	web	curl/8.7.1	login	2026-04-14 13:16:57.378696
48	5	127.0.0.1	web	Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/147.0.0.0 Safari/537.36	login	2026-04-14 13:20:14.911233
49	5	127.0.0.1	web	curl/8.7.1	login	2026-04-14 13:25:49.798746
50	5	127.0.0.1	web	curl/8.7.1	login	2026-04-14 13:27:23.258701
51	5	127.0.0.1	web	curl/8.7.1	login	2026-04-14 13:30:59.905827
52	1	127.0.0.1	web	curl/8.7.1	login	2026-04-14 13:31:59.510794
53	1	127.0.0.1	web	curl/8.7.1	login	2026-04-14 13:32:38.705743
54	7	127.0.0.1	web	curl/8.7.1	login	2026-04-14 13:32:43.455221
55	7	127.0.0.1	web	Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/147.0.0.0 Safari/537.36	login	2026-04-14 13:32:59.608043
56	7	127.0.0.1	web	curl/8.7.1	login	2026-04-14 13:34:34.070894
57	7	127.0.0.1	web	curl/8.7.1	login	2026-04-14 13:35:36.974156
58	5	127.0.0.1	web	Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/147.0.0.0 Safari/537.36	login	2026-04-14 13:39:10.023833
59	7	127.0.0.1	web	Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/147.0.0.0 Safari/537.36	login	2026-04-14 13:39:38.254722
60	1	127.0.0.1	web	curl/8.7.1	login	2026-04-14 13:40:37.079429
61	8	127.0.0.1	web	Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/147.0.0.0 Safari/537.36	login	2026-04-14 13:40:58.56573
62	1	127.0.0.1	web	curl/8.7.1	login	2026-04-14 13:48:18.066032
63	1	127.0.0.1	web	python-requests/2.33.1	login	2026-04-14 13:55:39.856902
64	1	127.0.0.1	web	curl/8.7.1	login	2026-04-14 13:56:37.926465
65	1	127.0.0.1	web	curl/8.7.1	login	2026-04-14 13:57:19.305827
66	1	127.0.0.1	web	python-requests/2.33.1	login	2026-04-14 15:30:07.412773
67	1	127.0.0.1	web	curl/8.7.1	login	2026-04-14 16:45:36.072787
68	1	127.0.0.1	web	curl/8.7.1	login	2026-04-14 18:41:58.557625
69	1	127.0.0.1	web	curl/8.7.1	login	2026-04-14 18:42:54.200301
70	1	127.0.0.1	web	curl/8.7.1	login	2026-04-14 18:43:07.777571
71	1	127.0.0.1	web	curl/8.7.1	login	2026-04-14 18:49:01.395624
72	1	127.0.0.1	web	curl/8.7.1	login	2026-04-14 18:50:41.02048
73	1	127.0.0.1	web	curl/8.7.1	login	2026-04-14 18:52:35.915747
74	1	127.0.0.1	web	curl/8.7.1	login	2026-04-14 18:52:54.22036
75	1	127.0.0.1	web	curl/8.7.1	login	2026-04-14 18:54:00.386281
76	1	127.0.0.1	web	curl/8.7.1	login	2026-04-14 18:54:07.251566
77	1	127.0.0.1	web	curl/8.7.1	login	2026-04-14 18:54:44.709262
78	1	127.0.0.1	web	curl/8.7.1	login	2026-04-14 19:07:02.090417
79	1	127.0.0.1	web	curl/8.7.1	login	2026-04-14 19:08:46.644047
80	1	127.0.0.1	web	curl/8.7.1	login	2026-04-14 19:20:40.883344
81	1	127.0.0.1	web	curl/8.7.1	login	2026-04-14 19:24:19.955468
82	1	127.0.0.1	web	curl/8.7.1	login	2026-04-14 19:29:47.679506
83	1	127.0.0.1	web	curl/8.7.1	login	2026-04-14 19:32:21.080982
84	1	127.0.0.1	web	curl/8.7.1	login	2026-04-14 19:39:03.43957
85	1	127.0.0.1	web	curl/8.7.1	login	2026-04-14 19:43:06.353141
86	1	127.0.0.1	web	curl/8.7.1	login	2026-04-14 19:44:01.587622
87	1	127.0.0.1	web	curl/8.7.1	login	2026-04-14 20:05:12.295818
88	1	127.0.0.1	web	curl/8.7.1	login	2026-04-14 20:08:08.654472
89	1	127.0.0.1	web	curl/8.7.1	login	2026-04-14 21:09:47.03756
90	1	127.0.0.1	web	Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/147.0.0.0 Safari/537.36	login	2026-04-14 21:25:49.05482
91	1	127.0.0.1	web	curl/8.7.1	login	2026-04-14 23:41:51.959792
92	1	127.0.0.1	web	curl/8.7.1	login	2026-04-14 23:41:56.253825
93	1	127.0.0.1	web	curl/8.7.1	login	2026-04-14 23:43:32.871796
94	1	127.0.0.1	web	curl/8.7.1	login	2026-04-14 23:43:55.619911
95	1	127.0.0.1	web	curl/8.7.1	login	2026-04-14 23:50:23.435737
96	1	127.0.0.1	web	curl/8.7.1	login	2026-04-14 23:51:22.356572
97	1	127.0.0.1	web	curl/8.7.1	login	2026-04-15 08:05:40.65614
98	1	127.0.0.1	web	curl/8.7.1	login	2026-04-15 08:13:42.483644
99	1	127.0.0.1	web	Werkzeug/3.0.1	login	2026-04-15 08:47:34.82865
100	5	127.0.0.1	web	Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/147.0.0.0 Safari/537.36	login	2026-04-15 08:53:37.688444
101	5	127.0.0.1	web	Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/147.0.0.0 Safari/537.36	login	2026-04-15 09:00:07.725574
102	5	127.0.0.1	web	curl/8.7.1	login	2026-04-15 09:04:43.881779
103	1	127.0.0.1	web	Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/147.0.0.0 Safari/537.36	login	2026-04-15 11:41:37.74397
\.


--
-- Data for Name: users; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.users (id, account, password_hash, realname, phone, role, status, last_login_at, created_at, updated_at, deleted_at, nickname, email, avatar, gender, summary, province, city, county, push_enabled, type, work_unit_type, work_unit_id, is_vip, vip_mode, is_vip_auto_renew, vip_auto_renew_mode, vip_overtime) FROM stdin;
7	fire_test	scrypt:32768:8:1$RQhMcTA3JDb181fH$f22cf3fa245f4f123ea2197976e8967ecbca30a27137b61fbaae1517c387e93347c3e40fa05458a25a23eb6ee7e63c0a7ca5543243f10cbef81e4f1f76c8b0bc	消防测试		fire	1	2026-04-14 13:39:38.254466	2026-04-13 23:31:21.159824	2026-04-14 13:39:38.256313	\N		\N							f	user	2	\N	f		f	0	\N
8	op_test	scrypt:32768:8:1$CzzqGH3z3uSbwRNF$8962ee0be8a17cec00515b4d07824030c9abc8fb1c1085d132af81fac538260fbe15eba1ad1b7f38d5cf133c30fd5ecf55687aa90e99a215e4cde9143cb36559	运营测试		operator	1	2026-04-14 13:40:58.565021	2026-04-13 23:31:21.227951	2026-04-14 13:40:58.566645	\N		\N							f	user	3	\N	f		f	0	\N
3	task2_user_1	scrypt:32768:8:1$RdeCTbU8d3s2pIIN$e894d5b8b05ffb961d43c1e2b9e7eca45b5dafe34a93bdfa1c329393bbe33d1f129fa2ad671120a40856f306caa910050297ac3b1df3d4b822f2eb5e92a73555	Task2 User 1		operator	1	\N	2026-04-13 23:08:12.82248	2026-04-13 23:08:32.293012	2026-04-13 23:08:32.292595		\N							f	user	3	\N	f		f	0	\N
4	task2_user_2	scrypt:32768:8:1$nWd95H75hyiPUiso$566ba02de0eb559fa36f6a01d23af7c77de1b57011f287ea2fae65b070883e3ba35fd9350acbe0dc211c92ad4b8b2dfc3dbcc1f194de8c2b6ed2fc4c38b3cad2	Task2 User 2		operator	1	\N	2026-04-13 23:08:12.902227	2026-04-13 23:08:32.303645	2026-04-13 23:08:32.30353		\N							f	user	3	\N	f		f	0	\N
6	eng_test2	scrypt:32768:8:1$3obJRquAVvutlbmz$061bb8f9d76d164f88eb6d611244120d2a200fe7e2fe1f2b9e5553492de0f0a0aba8f382440ab82646d98c12e8eed1cb409f726b2bd39f69730040cf4d834efe	工程测试二		service	1	\N	2026-04-13 23:31:21.091236	2026-04-13 23:31:21.091241	\N		\N							f	user	1	\N	f		f	0	\N
5	eng_test1	scrypt:32768:8:1$43op0y457JiOvHKz$e596d9d5ba7a1939ffbfa4abbbb01c9980b375b357f4a068697953102e4abc534afd4097617a1f2bf56b180835bc1dae347561e5de7cbf0a6d9b36d6cbd4e971	工程测试一		service	1	2026-04-15 09:04:43.880777	2026-04-13 23:31:21.018192	2026-04-15 09:04:43.905463	\N		\N							f	user	1	\N	f		f	0	\N
1	admin	scrypt:32768:8:1$tcv8namAfrWMCgNy$2a67b88d6145c659154d1343daa5c294ccb8216491904d4913a1c57f3f046a092bfdcd66f049dbbf7be24fd25e47f9765345404ff87f588a3e8178c2e6b75912	管理员	\N	admin	1	2026-04-15 11:41:37.742698	\N	2026-04-15 11:41:37.748112	\N		\N							f	user	0	\N	f		f	0	\N
\.


--
-- Data for Name: work_order_alarm_items; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.work_order_alarm_items (id, order_id, alarm_id, device_id, alarm_info, status, remark, created_at) FROM stdin;
1	1	\N	3069	离线告警	2		2023-04-03 13:27:11
2	1	\N	3071	离线告警	2		2023-04-03 13:27:11
15	15	\N	8069	光口1断开	1	已经解决	2023-11-30 11:21:49
16	15	\N	8069	光口0断开	1	已经解决	2023-11-30 11:21:50
17	15	\N	8069	光口3断开	1	已经解决	2023-11-30 11:21:50
18	15	\N	8069	光口2断开	1		2023-11-30 11:21:50
19	15	\N	8069	光口1断开	1	已经解决	2023-11-30 11:25:40
20	15	\N	8069	光口0断开	1	已经解决	2023-11-30 11:25:40
21	15	\N	8069	光口3断开	1	已经解决	2023-11-30 11:25:40
22	15	\N	8069	光口2断开	1		2023-11-30 11:25:40
23	15	\N	3019	离线告警	0		2023-11-30 11:25:40
24	15	\N	3069	离线告警	0		2023-11-30 11:25:40
25	15	\N	3568	离线告警	0		2023-11-30 11:25:40
26	15	\N	3566	离线告警	0		2023-11-30 11:25:40
27	15	\N	3558	离线告警	0		2023-11-30 11:25:40
28	15	\N	8069	光口1断开	1	已经解决	2023-11-30 11:25:43
29	15	\N	8069	光口0断开	1	已经解决	2023-11-30 11:25:43
30	15	\N	8069	光口3断开	1	已经解决	2023-11-30 11:25:43
31	15	\N	8069	光口2断开	1		2023-11-30 11:25:43
32	15	\N	3019	离线告警	0		2023-11-30 11:25:43
33	15	\N	3069	离线告警	0		2023-11-30 11:25:43
34	15	\N	3568	离线告警	0		2023-11-30 11:25:44
35	15	\N	3566	离线告警	0		2023-11-30 11:25:44
36	15	\N	3558	离线告警	0		2023-11-30 11:25:44
37	15	\N	8069	光口1断开	1	已经解决	2023-11-30 11:25:45
38	15	\N	8069	光口0断开	1	已经解决	2023-11-30 11:25:45
39	15	\N	8069	光口3断开	1	已经解决	2023-11-30 11:25:45
40	15	\N	8069	光口2断开	1		2023-11-30 11:25:45
41	15	\N	3019	离线告警	0		2023-11-30 11:25:45
42	15	\N	3069	离线告警	0		2023-11-30 11:25:45
43	15	\N	3568	离线告警	0		2023-11-30 11:25:45
44	15	\N	3566	离线告警	0		2023-11-30 11:25:45
45	15	\N	3558	离线告警	0		2023-11-30 11:25:45
46	15	\N	8069	光口1断开	1	已经解决	2023-11-30 11:25:49
47	15	\N	8069	光口0断开	1	已经解决	2023-11-30 11:25:49
48	15	\N	8069	光口3断开	1	已经解决	2023-11-30 11:25:49
49	15	\N	8069	光口2断开	1		2023-11-30 11:25:49
50	15	\N	3019	离线告警	0		2023-11-30 11:25:49
51	15	\N	3069	离线告警	0		2023-11-30 11:25:49
52	15	\N	3568	离线告警	0		2023-11-30 11:25:49
53	15	\N	3566	离线告警	0		2023-11-30 11:25:49
54	15	\N	3558	离线告警	0		2023-11-30 11:25:49
55	15	\N	8069	光口1断开	1	已经解决	2023-11-30 11:29:17
56	15	\N	8069	光口1断开	1	已经解决	2023-11-30 11:29:17
57	15	\N	8069	光口1断开	1	已经解决	2023-11-30 11:29:17
58	15	\N	8069	光口0断开	1	已经解决	2023-11-30 11:29:17
59	15	\N	8069	光口0断开	1	已经解决	2023-11-30 11:29:17
60	15	\N	8069	光口0断开	1	已经解决	2023-11-30 11:29:17
61	15	\N	8069	光口3断开	1	已经解决	2023-11-30 11:29:17
62	15	\N	8069	光口3断开	1	已经解决	2023-11-30 11:29:17
63	15	\N	8069	光口2断开	1		2023-11-30 11:29:17
64	15	\N	8069	光口2断开	1		2023-11-30 11:29:17
65	15	\N	3019	离线告警	0		2023-11-30 11:29:17
66	15	\N	3069	离线告警	0		2023-11-30 11:29:17
67	15	\N	3568	离线告警	0		2023-11-30 11:29:18
68	15	\N	3566	离线告警	0		2023-11-30 11:29:18
69	15	\N	3558	离线告警	0		2023-11-30 11:29:18
70	15	\N	8069	光口1断开	1	已经解决	2023-11-30 11:29:19
71	15	\N	8069	光口1断开	1	已经解决	2023-11-30 11:29:19
72	15	\N	8069	光口1断开	1	已经解决	2023-11-30 11:29:19
73	15	\N	8069	光口0断开	1	已经解决	2023-11-30 11:29:20
74	15	\N	8069	光口0断开	1	已经解决	2023-11-30 11:29:20
75	15	\N	8069	光口0断开	1	已经解决	2023-11-30 11:29:20
76	15	\N	8069	光口3断开	1	已经解决	2023-11-30 11:29:20
77	15	\N	8069	光口3断开	1	已经解决	2023-11-30 11:29:20
78	15	\N	8069	光口2断开	1		2023-11-30 11:29:20
79	15	\N	8069	光口2断开	1		2023-11-30 11:29:20
80	15	\N	3019	离线告警	0		2023-11-30 11:29:20
81	15	\N	3069	离线告警	0		2023-11-30 11:29:20
82	15	\N	3568	离线告警	0		2023-11-30 11:29:20
83	15	\N	3566	离线告警	0		2023-11-30 11:29:20
84	15	\N	3558	离线告警	0		2023-11-30 11:29:20
85	16	\N	8069	光口0断开	1	已经解决	2023-11-30 13:27:18
86	16	\N	8069	光口1断开	1	已经解决	2023-11-30 13:27:18
87	16	\N	8069	光口3断开	1	已经解决	2023-11-30 13:27:18
88	16	\N	8069	光口2断开	1		2023-11-30 13:27:18
89	16	\N	8069	光口1断开	1	已经解决	2023-11-30 13:27:18
90	16	\N	8069	光口0断开	1	已经解决	2023-11-30 13:27:18
91	16	\N	8069	光口3断开	1	已经解决	2023-11-30 13:27:18
92	16	\N	8069	光口2断开	1		2023-11-30 13:27:18
93	16	\N	8069	光口1断开	1	已经解决	2023-11-30 13:27:19
94	16	\N	8069	光口0断开	1	已经解决	2023-11-30 13:27:19
95	16	\N	8069	光口1断开	1	已经解决	2023-11-30 13:32:40
96	16	\N	8069	光口1断开	1	已经解决	2023-11-30 13:32:41
97	16	\N	8069	光口1断开	1	已经解决	2023-11-30 13:32:41
98	16	\N	8069	光口0断开	1	已经解决	2023-11-30 13:32:41
99	16	\N	8069	光口0断开	1	已经解决	2023-11-30 13:32:41
100	16	\N	8069	光口0断开	1	已经解决	2023-11-30 13:32:41
101	16	\N	8069	光口3断开	1	已经解决	2023-11-30 13:32:41
102	16	\N	8069	光口3断开	1	已经解决	2023-11-30 13:32:41
103	16	\N	8069	光口2断开	1		2023-11-30 13:32:41
104	16	\N	8069	光口2断开	1		2023-11-30 13:32:41
105	16	\N	3019	离线告警	0		2023-11-30 13:32:41
106	16	\N	3069	离线告警	0		2023-11-30 13:32:41
107	16	\N	3568	离线告警	0		2023-11-30 13:32:41
108	16	\N	3566	离线告警	0		2023-11-30 13:32:41
109	16	\N	3558	离线告警	0		2023-11-30 13:32:41
110	16	\N	3069	离线告警	0		2023-11-30 13:32:58
111	16	\N	3019	离线告警	0		2023-11-30 13:32:58
112	16	\N	8069	光口2断开	1		2023-11-30 13:32:58
113	16	\N	8069	光口2断开	1		2023-11-30 13:32:58
114	16	\N	8069	光口3断开	1	已经解决	2023-11-30 13:32:58
115	16	\N	8069	光口3断开	1	已经解决	2023-11-30 13:32:58
116	16	\N	8069	光口0断开	1	已经解决	2023-11-30 13:32:58
117	16	\N	8069	光口0断开	1	已经解决	2023-11-30 13:32:58
118	16	\N	8069	光口0断开	1	已经解决	2023-11-30 13:32:58
119	16	\N	8069	光口1断开	1	已经解决	2023-11-30 13:32:58
120	16	\N	8069	光口1断开	1	已经解决	2023-11-30 13:32:59
121	16	\N	8069	光口1断开	1	已经解决	2023-11-30 13:32:59
122	16	\N	3566	离线告警	0		2023-11-30 13:32:59
123	16	\N	3558	离线告警	0		2023-11-30 13:32:59
124	16	\N	3568	离线告警	0		2023-11-30 13:32:59
125	16	\N	3069	离线告警	0		2023-11-30 13:33:16
126	16	\N	3019	离线告警	0		2023-11-30 13:33:16
127	16	\N	8069	光口2断开	1		2023-11-30 13:33:16
128	16	\N	8069	光口2断开	1		2023-11-30 13:33:16
129	16	\N	8069	光口1断开	1	已经解决	2023-11-30 13:33:16
130	16	\N	8069	光口1断开	1	已经解决	2023-11-30 13:33:16
131	16	\N	8069	光口1断开	1	已经解决	2023-11-30 13:33:17
132	16	\N	8069	光口0断开	1	已经解决	2023-11-30 13:33:17
133	16	\N	8069	光口0断开	1	已经解决	2023-11-30 13:33:17
134	16	\N	8069	光口0断开	1	已经解决	2023-11-30 13:33:17
135	16	\N	8069	光口3断开	1	已经解决	2023-11-30 13:33:17
136	16	\N	8069	光口3断开	1	已经解决	2023-11-30 13:33:17
137	16	\N	3566	离线告警	0		2023-11-30 13:33:17
138	16	\N	3558	离线告警	0		2023-11-30 13:33:17
139	16	\N	3568	离线告警	0		2023-11-30 13:33:17
\.


--
-- Data for Name: work_order_history; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.work_order_history (id, order_id, title, created_by, created_at) FROM stdin;
1	1	王夏盈创建了维修工单	王夏盈	2023-04-03 13:27:11
2	2	王夏盈创建了维保工单	王夏盈	2023-04-03 13:27:31
3	3	王夏盈创建了维保工单	王夏盈	2023-04-03 13:27:40
4	3	闵开始维保工单:海外演示项目维保工单	5	2023-04-03 13:28:12
5	2	闵开始维保工单:海外演示项目维保工单	5	2023-04-03 13:28:28
6	3	闵将工单提交验收，工单状态变更为待验收	5	2023-04-03 13:28:44
26	1	闵开始维修工单:离线告警维修工单	5	2023-04-19 13:47:23
28	1	闵将工单提交验收，工单状态变更为待验收	5	2023-04-19 13:48:10
33	2	闵将工单提交验收，工单状态变更为待验收	5	2023-04-19 13:50:24
41	3	郭磊已验收通过，工单状态变更为已完成	郭磊	2023-04-19 14:00:32
42	2	郭磊已验收通过，工单状态变更为已完成	郭磊	2023-04-19 14:00:34
43	13	郭磊创建了维保工单	郭磊	2023-04-19 14:00:48
44	13	闵开始维保工单:海外演示项目维保工单	5	2023-04-19 14:01:01
58	15	tes创建了维修工单	tes	2023-11-30 11:21:49
59	15	大刘开始维修工单:30日月底维修工单	81	2023-11-30 03:22:05
60	15	大刘添加返厂订单返厂方式:自行带回	81	2023-11-30 03:23:04
61	15	大刘添加维修记录单	81	2023-11-30 03:23:36
62	15	大刘将工单提交验收，工单状态变更为待验收	81	2023-11-30 03:23:48
63	15	tes已验收通过，工单状态变更为已完成	tes	2023-11-30 03:24:12
64	16	tes创建了维修工单	tes	2023-11-30 13:27:18
65	16	大刘开始维修工单:30日下午处理光口故障	81	2023-11-30 05:28:59
66	16	大刘将工单提交验收，工单状态变更为待验收	81	2023-11-30 05:29:05
67	16	tes已验收通过，工单状态变更为已完成	tes	2023-11-30 05:29:22
68	15	大刘将光口1断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:23
69	15	大刘将光口0断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:23
70	15	大刘将光口3断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:23
71	15	大刘将光口2断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:23
72	15	大刘将光口1断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:23
73	15	大刘将光口0断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:23
74	15	大刘将光口3断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:23
75	15	大刘将光口2断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:23
76	15	大刘将光口1断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:24
77	15	大刘将光口2断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:24
78	15	大刘将光口0断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:24
79	15	大刘将光口3断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:24
80	15	大刘将光口1断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:24
81	15	大刘将光口2断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:24
82	15	大刘将光口0断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:24
83	15	大刘将光口3断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:24
84	15	大刘将光口1断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:24
85	15	大刘将光口2断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:24
86	15	大刘将光口0断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:24
87	15	大刘将光口3断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:24
88	15	大刘将光口1断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:24
89	15	大刘将光口2断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:24
90	15	大刘将光口0断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:24
91	15	大刘将光口3断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:24
92	15	大刘将光口1断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:25
93	15	大刘将光口0断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:25
94	15	大刘将光口3断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:25
95	15	大刘将光口2断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:25
96	15	大刘将光口1断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:25
97	15	大刘将光口2断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:25
98	15	大刘将光口3断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:25
99	15	大刘将光口0断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:25
100	15	大刘将光口1断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:25
101	15	大刘将光口2断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:25
102	15	大刘将光口3断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:25
103	15	大刘将光口0断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:25
104	15	大刘将光口1断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:25
105	16	大刘将光口2断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:25
106	16	大刘将光口3断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:25
107	15	大刘将光口0断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:25
108	15	大刘将光口1断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:26
109	16	大刘将光口2断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:26
110	15	大刘将光口0断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:26
111	16	大刘将光口3断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:26
112	16	大刘将光口1断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:26
113	16	大刘将光口2断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:26
114	16	大刘将光口0断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:26
115	16	大刘将光口3断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:26
116	16	大刘将光口1断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:26
117	16	大刘将光口2断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:26
118	16	大刘将光口0断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:26
119	16	大刘将光口3断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:26
120	16	大刘将光口1断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:26
121	16	大刘将光口2断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:26
122	16	大刘将光口3断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:26
123	16	大刘将光口0断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:26
124	16	大刘将光口1断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:26
125	16	大刘将光口2断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:27
126	16	大刘将光口3断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:27
127	16	大刘将光口0断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:27
128	16	大刘将光口1断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:27
129	16	大刘将光口2断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:27
130	16	大刘将光口0断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:27
131	16	大刘将光口3断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:27
132	16	大刘将光口1断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:27
133	16	大刘将光口3断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:27
134	16	大刘将光口2断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:27
135	16	大刘将光口0断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:27
136	16	大刘将光口1断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:27
137	16	大刘将光口0断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:27
138	16	大刘将光口1断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:27
139	16	大刘将光口0断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:28
140	16	大刘将光口1断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:28
141	16	大刘将光口0断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:28
142	16	大刘将光口1断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:28
143	16	大刘将光口0断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:28
144	16	大刘将光口1断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:28
145	16	大刘将光口0断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:28
146	16	大刘将光口1断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:28
147	16	大刘将光口0断开改为已解决，并备注:测试解决问题	81	2023-11-30 06:00:28
148	15	大刘将光口1断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:45
149	15	大刘将光口3断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:45
150	15	大刘将光口0断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:45
151	15	大刘将光口2断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:45
152	15	大刘将光口1断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:45
153	15	大刘将光口2断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:45
154	15	大刘将光口0断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:45
155	15	大刘将光口3断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:45
156	15	大刘将光口1断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:45
157	15	大刘将光口2断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:45
158	15	大刘将光口0断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:45
159	15	大刘将光口3断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:45
160	15	大刘将光口1断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:45
161	15	大刘将光口2断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:46
162	15	大刘将光口3断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:46
163	15	大刘将光口0断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:46
164	15	大刘将光口1断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:46
165	15	大刘将光口2断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:46
166	15	大刘将光口3断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:46
167	15	大刘将光口0断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:46
168	15	大刘将光口1断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:46
169	15	大刘将光口3断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:46
170	15	大刘将光口2断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:46
171	15	大刘将光口0断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:46
172	15	大刘将光口1断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:46
173	15	大刘将光口2断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:46
174	15	大刘将光口3断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:46
175	15	大刘将光口0断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:46
176	15	大刘将光口1断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:46
177	15	大刘将光口2断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:47
178	15	大刘将光口3断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:47
179	15	大刘将光口0断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:47
180	15	大刘将光口1断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:47
181	15	大刘将光口2断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:47
182	15	大刘将光口3断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:47
183	15	大刘将光口0断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:47
184	15	大刘将光口1断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:47
185	16	大刘将光口2断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:47
186	16	大刘将光口3断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:47
187	15	大刘将光口0断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:47
188	15	大刘将光口1断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:47
189	16	大刘将光口2断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:47
190	16	大刘将光口3断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:47
191	15	大刘将光口0断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:47
192	16	大刘将光口1断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:47
193	16	大刘将光口2断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:47
194	16	大刘将光口3断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:47
195	16	大刘将光口0断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:47
196	16	大刘将光口1断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:48
197	16	大刘将光口2断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:48
198	16	大刘将光口3断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:48
199	16	大刘将光口0断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:48
200	16	大刘将光口1断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:48
201	16	大刘将光口2断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:48
202	16	大刘将光口3断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:48
203	16	大刘将光口0断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:48
204	16	大刘将光口1断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:48
205	16	大刘将光口2断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:48
206	16	大刘将光口3断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:48
207	16	大刘将光口0断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:48
208	16	大刘将光口1断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:48
209	16	大刘将光口2断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:48
210	16	大刘将光口3断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:48
211	16	大刘将光口0断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:48
212	16	大刘将光口1断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:49
213	16	大刘将光口2断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:49
214	16	大刘将光口3断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:49
215	16	大刘将光口0断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:49
216	16	大刘将光口1断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:49
217	16	大刘将光口0断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:49
218	16	大刘将光口1断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:49
219	16	大刘将光口0断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:49
220	16	大刘将光口1断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:49
221	16	大刘将光口0断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:49
222	16	大刘将光口1断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:50
223	16	大刘将光口0断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:50
224	16	大刘将光口1断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:50
225	16	大刘将光口0断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:50
226	16	大刘将光口1断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:50
227	16	大刘将光口0断开改为已解决，并备注:已经解决	81	2023-11-30 06:15:50
228	15	大刘运维将光口2断开改为已解决	81	2023-12-01 01:46:10
229	15	大刘运维将光口2断开改为已解决	81	2023-12-01 01:46:10
230	15	大刘运维将光口2断开改为已解决	81	2023-12-01 01:46:10
231	15	大刘运维将光口2断开改为已解决	81	2023-12-01 01:46:11
232	15	大刘运维将光口2断开改为已解决	81	2023-12-01 01:46:11
233	15	大刘运维将光口2断开改为已解决	81	2023-12-01 01:46:11
234	15	大刘运维将光口2断开改为已解决	81	2023-12-01 01:46:11
235	15	大刘运维将光口2断开改为已解决	81	2023-12-01 01:46:11
236	15	大刘运维将光口2断开改为已解决	81	2023-12-01 01:46:11
237	16	大刘运维将光口2断开改为已解决	81	2023-12-01 01:46:11
238	16	大刘运维将光口2断开改为已解决	81	2023-12-01 01:46:11
239	16	大刘运维将光口2断开改为已解决	81	2023-12-01 01:46:12
240	16	大刘运维将光口2断开改为已解决	81	2023-12-01 01:46:12
241	16	大刘运维将光口2断开改为已解决	81	2023-12-01 01:46:12
242	16	大刘运维将光口2断开改为已解决	81	2023-12-01 01:46:12
243	16	大刘运维将光口2断开改为已解决	81	2023-12-01 01:46:12
244	16	大刘运维将光口2断开改为已解决	81	2023-12-01 01:46:12
\.


--
-- Data for Name: work_order_maintenance_items; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.work_order_maintenance_items (id, order_id, maintenance_type, title, status, remark, created_at) FROM stdin;
24	13	1	设备清灰	0		2023-04-19 14:00:48
25	13	2	设备运行检查	0		2023-04-19 14:00:48
26	13	3	设备指标测试	0		2023-04-19 14:00:48
27	13	4	通话质量测试	0		2023-04-19 14:00:48
\.


--
-- Data for Name: work_orders; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.work_orders (id, order_no, type, name, description, status, audit_remarks, personnel_ids, created_by, started_at, finished_at, created_at, updated_at, deleted_at, project_id) FROM stdin;
2	GD20230403002	1	海外演示项目维保工单		4		[5]	王夏盈	2023-04-03 00:00:00	2023-05-09 00:00:00	2023-04-03 13:27:31	2023-04-19 14:00:34	\N	19
3	GD20230403003	1	海外演示项目维保工单	维保维修	4		[5]	王夏盈	2023-04-03 00:00:00	2023-05-09 00:00:00	2023-04-03 13:27:40	2023-04-19 14:00:32	\N	19
13	GD20230419003	1	海外演示项目维保工单		1		[5]	郭磊	2023-04-19 00:00:00	\N	2023-04-19 14:00:48	2023-04-19 14:01:01	\N	19
1	GD20230403001	0	离线告警维修工单	故障告警维修工单	2		[5]	王夏盈	2023-04-03 00:00:00	\N	2023-04-03 13:27:11	2023-04-19 13:48:10	\N	1
15	GD20231130001	0	30日月底维修工单	光口告警	4		[81]	tes	2023-11-30 00:00:00	2023-12-01 00:00:00	2023-11-30 11:21:49	2023-11-30 11:24:11	\N	1
16	GD20231130002	0	30日下午处理光口故障	故障	4		[81]	tes	2023-11-30 00:00:00	2023-12-01 00:00:00	2023-11-30 13:27:18	2023-11-30 13:29:21	\N	1
\.


--
-- Data for Name: work_units; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.work_units (id, parent_id, type, level, name, province, city, county, address, leader, contact, sort_order, tag, status, created_at, updated_at, deleted_at) FROM stdin;
1	\N	2	0	上海市消防救援总队	310000	310100		中山西路229号	王建华	18017369982	50		1	2022-03-04 02:11:45	2022-08-31 06:06:50	\N
2	1	2	1	宝山区消防救援支队	310000	310100	310113	蕰川路2119号	邓志勇	13524262984	50		1	2022-03-04 02:13:51	2022-08-31 06:07:08	\N
3	\N	1	0	和源通信（上海）股份有限公司	310000	310100	310107	武威路88号19号楼6楼	邓平	15900976494	50		1	2022-03-11 08:14:02	2022-08-31 06:07:39	\N
4	1	2	1	杨浦区消防救援支队	310000	310100	310110	周家嘴路3097号	张建辉	13636393979	50		1	2022-03-30 09:07:46	2022-08-31 06:07:58	\N
5	1	2	1	松江区消防救援支队	310000	310100	310117	松东路378号	王景亮	13361800535	50		1	2022-03-30 09:09:44	2022-08-31 06:08:18	\N
6	1	2	1	虹口区消防救援支队	310000	310100	310109	昆明路399号	刘勇辉	13636660464	50		1	2022-03-30 09:13:17	2022-08-31 06:08:39	\N
7	1	2	1	嘉定区消防救援支队	310000	310100	310114	阳川路119号	胡骏松	15900976494	50		1	2022-03-30 09:14:41	2022-08-31 06:09:18	\N
8	1	2	1	黄浦区消防救援支队	310000	310100	310101	白渡路66号	郑志强	15692111506	50		1	2022-03-30 09:16:39	2022-08-31 06:09:48	\N
9	1	2	1	徐汇区消防救援支队	310000	310100	310104	武宣路150号	胡瑞	13851869911	50		1	2022-03-30 09:17:54	2022-08-31 06:10:06	\N
10	1	2	1	长宁区消防救援支队	310000	310100	310105	中山西路207号	党栋	13911154974	50		1	2022-03-30 09:19:02	2022-03-30 09:19:02	\N
11	1	2	1	静安区消防救援支队	310000	310100	310106	愚园路350号	文俊杰	13609905088	50		1	2022-03-30 09:21:58	2022-03-30 09:21:58	\N
12	1	2	1	普陀区消防救援支队	310000	310100	310107	真光路519号	杨俊杰	13482779221	50		1	2022-03-30 09:23:10	2022-03-30 09:23:10	\N
13	1	2	1	浦东新区消防救援支队	310000	310100	310115	杜鹃路260号	李裕晶	15002089286	50		1	2022-03-30 09:24:37	2022-03-30 09:24:37	\N
14	1	2	1	金山区消防救援支队	310000	310100	310116	亭枫公路3228号	杨顺凯	13524754125	50		1	2022-03-30 09:25:46	2022-03-30 09:25:46	\N
15	1	2	1	青浦区消防救援支队	310000	310100	310118	胜利路1828号	文娇	15202124674	50		1	2022-03-30 09:27:10	2022-03-30 09:27:10	\N
16	1	2	1	奉贤区消防救援支队	310000	310100	310120	南奉公路6815号	李华伟	15601873096	50		1	2022-03-30 09:28:26	2022-03-30 09:28:26	\N
17	1	2	1	闵行区消防救援支队	310000	310100	310112	莘松路585号	仝宝	13718383655	50		1	2022-03-30 09:30:02	2022-03-30 09:30:02	\N
18	1	2	1	崇明区消防救援支队	310000	310100	310151	育麟桥路385号	谭智卿	13928707588	50		1	2022-03-30 09:31:15	2022-03-30 09:31:15	\N
19	30	3	1	国家会展中心(上海)有限责任公司	310000	310100	310118	崧泽大道333号	刘威	13648754736	50		1	2022-03-30 09:31:15	2022-10-10 05:44:14	\N
20	30	3	1	上海翔殷路隧道建设发展有限公司	310000	310100	310115	五洲大道28号	侯叶君	17028425606	50		1	2022-03-30 09:31:15	2022-10-10 05:44:26	\N
21	29	3	1	上海瑞明置业有限公司	310000	310100	310115	浦东南路111号	赵禕博	13338355093	50		1	2022-03-30 09:31:15	2022-10-10 05:42:31	\N
22	29	3	2	中环购物广场	310000	310100	310107	真光路1288号	张文华	18937444048	50		1	2022-03-30 09:31:15	2023-06-26 08:21:41	\N
23	25	3	1	中芯南方集成电路制造有限公司	310000	310100	310115	哈雷路59号	张琰	18122840485	50		1	2022-03-30 09:31:15	2022-04-06 03:15:40	\N
24	25	3	1	上海博物馆安保管理有限责任公司	310000	310100	310115	世纪大道1952号	郭小会	13298333874	50		1	2022-03-30 09:31:15	2022-04-06 03:16:11	\N
25	34	3	1	上海物业管理集团1	310000	310100	310115	中兴路23号2栋	张文红	13032020394	50		1	2022-03-30 09:31:15	2022-10-10 08:46:20	\N
29	34	3	1	上海物业管理集团2	310000	310100	310101	X	刘强	13568565485	50		1	2022-10-10 05:42:11	2022-10-10 08:46:26	\N
30	34	3	1	上海物业管理集团3	310000	310100	310106	X	李文来	13654854582	50		1	2022-10-10 05:44:03	2022-10-10 08:46:34	\N
31	36	1	1	服务单位1	310000	310100	310101	国安路122	李二	13651855698	50		1	2022-10-10 05:58:13	2022-10-13 03:00:36	\N
32	36	1	1	服务单位2	310000	310100	310107	国安路133	范德	13658458745	50		1	2022-10-10 05:58:59	2022-10-13 03:00:39	\N
33	36	1	1	服务单位3	310000	310100	310106	西藏北路899	王尔	16585458458	50		1	2022-10-10 05:59:58	2022-10-13 03:00:42	\N
34	\N	3	0	上海物业管理集团总部	310000	310100	310118	松经路88号	张红波	13512542514	50		1	2022-10-10 08:46:05	2022-10-10 08:46:05	\N
36	\N	1	0	上海和源通信工程总	310000	310100	310107	武威路88弄	刘威	15534589655	50		1	2022-10-13 03:00:20	2022-10-13 03:00:20	\N
37	34	3	1	办公室平台	310000	310100	310107	武威路88号19号楼6楼	郭磊	15900976494	50		1	2022-10-24 02:37:34	2022-10-24 05:29:17	\N
38	3	1	1	和源通信（上海）股份有限公司-展示	310000	310100	310107	武威路88号19号楼6楼	郭磊	15900976494	50		1	2022-10-24 05:35:12	2022-10-24 05:50:33	\N
39	38	1	2	展示	310000	310100	310107	武威路88号19号楼6楼	郭磊	15900976494	50		1	2022-10-24 05:52:21	2022-10-31 06:17:09	\N
40	3	1	1	国际客运中心-工程	310000	310100	310109	东大名路500	郭磊	15900976494	50		1	2022-10-31 06:16:24	2022-12-05 07:07:33	\N
41	34	3	1	国际客运中心-运营	310000	310100	310109	北大路500	郭磊	15900976494	50		1	2022-10-31 06:17:51	2022-12-05 07:07:37	\N
42	\N	3	0	上海中鑫智谷物业公司	310000	310100	310107	武威路88弄19号楼6楼	张永样	13524352435	50		1	2023-01-11 05:52:06	2023-01-11 05:52:06	\N
43	3	1	1	和源通信（新加坡）股份有限公司	310000	310100	310107	武威路88号19号楼6楼	刘勇	13625162536	50		1	2023-03-10 01:54:02	2023-03-10 01:56:45	\N
44	\N	3	0	测试环境运营	310000	310100	310107	普陀区	13333333333	13333333333	50		1	2024-08-30 10:08:47	2024-08-30 10:08:47	\N
46	\N	2	0	测试服务单位A							50		1	2026-04-13 21:19:27.485095	2026-04-13 21:23:17.098485	2026-04-13 21:23:17.098177
45	\N	1	0	测试服务单位A-改	北京				李四	13800000000	50		1	2026-04-13 21:19:27.444653	2026-04-13 21:25:49.294299	2026-04-13 21:25:49.294073
47	\N	2	0	测试服务单位A							50		1	2026-04-13 21:23:17.120184	2026-04-13 21:25:49.305269	2026-04-13 21:25:49.305132
48	\N	1	0	I2-test-self-parent-check							50		1	2026-04-13 21:43:05.635801	2026-04-13 21:43:05.684678	2026-04-13 21:43:05.684383
49	\N	1	0	冒烟测试单位-001					冒烟修改	10000000000	50		1	2026-04-13 22:36:28.08768	2026-04-13 22:36:28.158095	2026-04-13 22:36:28.157808
\.


--
-- Name: alarm_codes_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.alarm_codes_id_seq', 30, true);


--
-- Name: alarm_rules_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.alarm_rules_id_seq', 34, true);


--
-- Name: alarms_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.alarms_id_seq', 8, true);


--
-- Name: areas_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.areas_id_seq', 6, true);


--
-- Name: departments_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.departments_id_seq', 120, true);


--
-- Name: device_bindings_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.device_bindings_id_seq', 4, true);


--
-- Name: devices_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.devices_id_seq', 10834, true);


--
-- Name: driver_alarm_codes_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.driver_alarm_codes_id_seq', 59, true);


--
-- Name: driver_params_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.driver_params_id_seq', 163, true);


--
-- Name: driver_targets_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.driver_targets_id_seq', 7, true);


--
-- Name: drivers_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.drivers_id_seq', 9, true);


--
-- Name: floors_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.floors_id_seq', 7, true);


--
-- Name: notifications_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.notifications_id_seq', 8, true);


--
-- Name: operation_logs_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.operation_logs_id_seq', 456, true);


--
-- Name: patrol_checkins_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.patrol_checkins_id_seq', 83, true);


--
-- Name: patrol_checkpoints_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.patrol_checkpoints_id_seq', 105, true);


--
-- Name: patrol_exceptions_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.patrol_exceptions_id_seq', 1, false);


--
-- Name: patrol_plans_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.patrol_plans_id_seq', 3, true);


--
-- Name: patrol_route_points_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.patrol_route_points_id_seq', 42, true);


--
-- Name: patrol_routes_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.patrol_routes_id_seq', 36, true);


--
-- Name: patrol_tasks_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.patrol_tasks_id_seq', 43, true);


--
-- Name: personnel_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.personnel_id_seq', 98, true);


--
-- Name: product_types_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.product_types_id_seq', 120, true);


--
-- Name: projects_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.projects_id_seq', 59, true);


--
-- Name: recordings_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.recordings_id_seq', 3926, true);


--
-- Name: service_accounts_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.service_accounts_id_seq', 5, true);


--
-- Name: systems_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.systems_id_seq', 434, true);


--
-- Name: talkie_reports_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.talkie_reports_id_seq', 2, true);


--
-- Name: user_login_logs_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.user_login_logs_id_seq', 103, true);


--
-- Name: users_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.users_id_seq', 8, true);


--
-- Name: work_order_alarm_items_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.work_order_alarm_items_id_seq', 139, true);


--
-- Name: work_order_history_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.work_order_history_id_seq', 244, true);


--
-- Name: work_order_maintenance_items_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.work_order_maintenance_items_id_seq', 27, true);


--
-- Name: work_orders_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.work_orders_id_seq', 16, true);


--
-- Name: work_units_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.work_units_id_seq', 49, true);


--
-- Name: alarm_codes alarm_codes_code_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.alarm_codes
    ADD CONSTRAINT alarm_codes_code_key UNIQUE (code);


--
-- Name: alarm_codes alarm_codes_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.alarm_codes
    ADD CONSTRAINT alarm_codes_pkey PRIMARY KEY (id);


--
-- Name: alarm_rules alarm_rules_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.alarm_rules
    ADD CONSTRAINT alarm_rules_pkey PRIMARY KEY (id);


--
-- Name: alarms alarms_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.alarms
    ADD CONSTRAINT alarms_pkey PRIMARY KEY (id);


--
-- Name: areas areas_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.areas
    ADD CONSTRAINT areas_pkey PRIMARY KEY (id);


--
-- Name: departments departments_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.departments
    ADD CONSTRAINT departments_pkey PRIMARY KEY (id);


--
-- Name: device_bindings device_bindings_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.device_bindings
    ADD CONSTRAINT device_bindings_pkey PRIMARY KEY (id);


--
-- Name: devices devices_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.devices
    ADD CONSTRAINT devices_pkey PRIMARY KEY (id);


--
-- Name: driver_alarm_codes driver_alarm_codes_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.driver_alarm_codes
    ADD CONSTRAINT driver_alarm_codes_pkey PRIMARY KEY (id);


--
-- Name: driver_params driver_params_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.driver_params
    ADD CONSTRAINT driver_params_pkey PRIMARY KEY (id);


--
-- Name: driver_targets driver_targets_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.driver_targets
    ADD CONSTRAINT driver_targets_pkey PRIMARY KEY (id);


--
-- Name: drivers drivers_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.drivers
    ADD CONSTRAINT drivers_pkey PRIMARY KEY (id);


--
-- Name: floors floors_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.floors
    ADD CONSTRAINT floors_pkey PRIMARY KEY (id);


--
-- Name: notifications notifications_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.notifications
    ADD CONSTRAINT notifications_pkey PRIMARY KEY (id);


--
-- Name: operation_logs operation_logs_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.operation_logs
    ADD CONSTRAINT operation_logs_pkey PRIMARY KEY (id);


--
-- Name: patrol_checkins patrol_checkins_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.patrol_checkins
    ADD CONSTRAINT patrol_checkins_pkey PRIMARY KEY (id);


--
-- Name: patrol_checkpoints patrol_checkpoints_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.patrol_checkpoints
    ADD CONSTRAINT patrol_checkpoints_pkey PRIMARY KEY (id);


--
-- Name: patrol_exceptions patrol_exceptions_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.patrol_exceptions
    ADD CONSTRAINT patrol_exceptions_pkey PRIMARY KEY (id);


--
-- Name: patrol_plans patrol_plans_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.patrol_plans
    ADD CONSTRAINT patrol_plans_pkey PRIMARY KEY (id);


--
-- Name: patrol_route_points patrol_route_points_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.patrol_route_points
    ADD CONSTRAINT patrol_route_points_pkey PRIMARY KEY (id);


--
-- Name: patrol_routes patrol_routes_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.patrol_routes
    ADD CONSTRAINT patrol_routes_pkey PRIMARY KEY (id);


--
-- Name: patrol_tasks patrol_tasks_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.patrol_tasks
    ADD CONSTRAINT patrol_tasks_pkey PRIMARY KEY (id);


--
-- Name: personnel personnel_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.personnel
    ADD CONSTRAINT personnel_pkey PRIMARY KEY (id);


--
-- Name: product_types product_types_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.product_types
    ADD CONSTRAINT product_types_pkey PRIMARY KEY (id);


--
-- Name: project_contact_users project_contact_users_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.project_contact_users
    ADD CONSTRAINT project_contact_users_pkey PRIMARY KEY (project_id, user_id);


--
-- Name: project_engineering_users project_engineering_users_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.project_engineering_users
    ADD CONSTRAINT project_engineering_users_pkey PRIMARY KEY (project_id, user_id);


--
-- Name: project_maintenance_users project_maintenance_users_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.project_maintenance_users
    ADD CONSTRAINT project_maintenance_users_pkey PRIMARY KEY (project_id, user_id);


--
-- Name: projects projects_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.projects
    ADD CONSTRAINT projects_pkey PRIMARY KEY (id);


--
-- Name: recordings recordings_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.recordings
    ADD CONSTRAINT recordings_pkey PRIMARY KEY (id);


--
-- Name: service_accounts service_accounts_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.service_accounts
    ADD CONSTRAINT service_accounts_pkey PRIMARY KEY (id);


--
-- Name: systems systems_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.systems
    ADD CONSTRAINT systems_pkey PRIMARY KEY (id);


--
-- Name: talkie_reports talkie_reports_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.talkie_reports
    ADD CONSTRAINT talkie_reports_pkey PRIMARY KEY (id);


--
-- Name: alarm_rules uq_alarm_rules_type_code; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.alarm_rules
    ADD CONSTRAINT uq_alarm_rules_type_code UNIQUE (device_type, alarm_code);


--
-- Name: driver_alarm_codes uq_driver_alarm_code; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.driver_alarm_codes
    ADD CONSTRAINT uq_driver_alarm_code UNIQUE (driver_id, code);


--
-- Name: driver_params uq_driver_param; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.driver_params
    ADD CONSTRAINT uq_driver_param UNIQUE (driver_id, param_code);


--
-- Name: driver_targets uq_edge_driver_target; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.driver_targets
    ADD CONSTRAINT uq_edge_driver_target UNIQUE (edge_sa_id, driver_name);


--
-- Name: user_login_logs user_login_logs_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.user_login_logs
    ADD CONSTRAINT user_login_logs_pkey PRIMARY KEY (id);


--
-- Name: users users_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_pkey PRIMARY KEY (id);


--
-- Name: work_order_alarm_items work_order_alarm_items_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.work_order_alarm_items
    ADD CONSTRAINT work_order_alarm_items_pkey PRIMARY KEY (id);


--
-- Name: work_order_history work_order_history_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.work_order_history
    ADD CONSTRAINT work_order_history_pkey PRIMARY KEY (id);


--
-- Name: work_order_maintenance_items work_order_maintenance_items_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.work_order_maintenance_items
    ADD CONSTRAINT work_order_maintenance_items_pkey PRIMARY KEY (id);


--
-- Name: work_orders work_orders_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.work_orders
    ADD CONSTRAINT work_orders_pkey PRIMARY KEY (id);


--
-- Name: work_units work_units_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.work_units
    ADD CONSTRAINT work_units_pkey PRIMARY KEY (id);


--
-- Name: idx_alarms_device_created; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_alarms_device_created ON public.alarms USING btree (device_id, created_at DESC);


--
-- Name: idx_alarms_status_created; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_alarms_status_created ON public.alarms USING btree (status, created_at DESC);


--
-- Name: idx_alarms_system_created; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_alarms_system_created ON public.alarms USING btree (system_id, created_at DESC);


--
-- Name: idx_drivers_name_version_active; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_drivers_name_version_active ON public.drivers USING btree (name, version);


--
-- Name: idx_notifications_user_unread; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_notifications_user_unread ON public.notifications USING btree (user_id, created_at DESC) WHERE (read_at IS NULL);


--
-- Name: idx_recordings_device_start; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_recordings_device_start ON public.recordings USING btree (device_id, start_time DESC);


--
-- Name: idx_service_accounts_prefix; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_service_accounts_prefix ON public.service_accounts USING btree (api_key_prefix) WHERE (deleted_at IS NULL);


--
-- Name: idx_talkie_reports_device_time; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_talkie_reports_device_time ON public.talkie_reports USING btree (device_id, reported_at DESC);


--
-- Name: idx_work_orders_status_type; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_work_orders_status_type ON public.work_orders USING btree (status, type, created_at DESC);


--
-- Name: ix_driver_alarm_codes_driver_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_driver_alarm_codes_driver_id ON public.driver_alarm_codes USING btree (driver_id);


--
-- Name: ix_driver_params_driver_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_driver_params_driver_id ON public.driver_params USING btree (driver_id);


--
-- Name: ix_driver_targets_driver_name; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_driver_targets_driver_name ON public.driver_targets USING btree (driver_name);


--
-- Name: ix_driver_targets_edge_sa_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_driver_targets_edge_sa_id ON public.driver_targets USING btree (edge_sa_id);


--
-- Name: ix_drivers_name; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_drivers_name ON public.drivers USING btree (name);


--
-- Name: ix_drivers_sha256; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_drivers_sha256 ON public.drivers USING btree (sha256);


--
-- Name: ix_talkie_reports_device_code; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_talkie_reports_device_code ON public.talkie_reports USING btree (device_code);


--
-- Name: ix_talkie_reports_device_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_talkie_reports_device_id ON public.talkie_reports USING btree (device_id);


--
-- Name: ix_talkie_reports_project_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_talkie_reports_project_id ON public.talkie_reports USING btree (project_id);


--
-- Name: ix_talkie_reports_reported_at; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_talkie_reports_reported_at ON public.talkie_reports USING btree (reported_at);


--
-- Name: uq_alarms_active_per_device; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX uq_alarms_active_per_device ON public.alarms USING btree (device_id, alarm_type) WHERE ((status)::text = 'pending'::text);


--
-- Name: uq_devices_code_active; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX uq_devices_code_active ON public.devices USING btree (device_code) WHERE ((deleted_at IS NULL) AND (device_code IS NOT NULL));


--
-- Name: uq_drivers_name_version_active; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX uq_drivers_name_version_active ON public.drivers USING btree (name, version) WHERE (deleted_at IS NULL);


--
-- Name: uq_patrol_tasks_plan_date; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX uq_patrol_tasks_plan_date ON public.patrol_tasks USING btree (plan_id, task_date) WHERE (plan_id IS NOT NULL);


--
-- Name: uq_projects_code_active; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX uq_projects_code_active ON public.projects USING btree (code) WHERE (deleted_at IS NULL);


--
-- Name: uq_service_accounts_name_active; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX uq_service_accounts_name_active ON public.service_accounts USING btree (name) WHERE (deleted_at IS NULL);


--
-- Name: uq_systems_code_active; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX uq_systems_code_active ON public.systems USING btree (code) WHERE ((deleted_at IS NULL) AND ((code)::text <> ''::text));


--
-- Name: uq_users_account_active; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX uq_users_account_active ON public.users USING btree (account) WHERE (deleted_at IS NULL);


--
-- Name: uq_users_email_active; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX uq_users_email_active ON public.users USING btree (email) WHERE ((deleted_at IS NULL) AND (email IS NOT NULL));


--
-- Name: uq_work_orders_order_no; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX uq_work_orders_order_no ON public.work_orders USING btree (order_no) WHERE (deleted_at IS NULL);


--
-- Name: alarms alarms_area_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.alarms
    ADD CONSTRAINT alarms_area_id_fkey FOREIGN KEY (area_id) REFERENCES public.areas(id) ON DELETE SET NULL NOT VALID;


--
-- Name: alarms alarms_device_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.alarms
    ADD CONSTRAINT alarms_device_id_fkey FOREIGN KEY (device_id) REFERENCES public.devices(id) ON DELETE SET NULL NOT VALID;


--
-- Name: alarms alarms_floor_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.alarms
    ADD CONSTRAINT alarms_floor_id_fkey FOREIGN KEY (floor_id) REFERENCES public.floors(id) ON DELETE SET NULL NOT VALID;


--
-- Name: alarms alarms_handled_by_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.alarms
    ADD CONSTRAINT alarms_handled_by_fkey FOREIGN KEY (handled_by) REFERENCES public.users(id) ON DELETE SET NULL NOT VALID;


--
-- Name: alarms alarms_project_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.alarms
    ADD CONSTRAINT alarms_project_id_fkey FOREIGN KEY (project_id) REFERENCES public.projects(id) ON DELETE SET NULL NOT VALID;


--
-- Name: areas areas_project_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.areas
    ADD CONSTRAINT areas_project_id_fkey FOREIGN KEY (project_id) REFERENCES public.projects(id) ON DELETE SET NULL NOT VALID;


--
-- Name: departments departments_project_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.departments
    ADD CONSTRAINT departments_project_id_fkey FOREIGN KEY (project_id) REFERENCES public.projects(id) ON DELETE CASCADE NOT VALID;


--
-- Name: device_bindings device_bindings_device_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.device_bindings
    ADD CONSTRAINT device_bindings_device_id_fkey FOREIGN KEY (device_id) REFERENCES public.devices(id) ON DELETE CASCADE NOT VALID;


--
-- Name: device_bindings device_bindings_personnel_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.device_bindings
    ADD CONSTRAINT device_bindings_personnel_id_fkey FOREIGN KEY (personnel_id) REFERENCES public.personnel(id) ON DELETE CASCADE NOT VALID;


--
-- Name: devices devices_area_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.devices
    ADD CONSTRAINT devices_area_id_fkey FOREIGN KEY (area_id) REFERENCES public.areas(id) ON DELETE SET NULL NOT VALID;


--
-- Name: devices devices_floor_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.devices
    ADD CONSTRAINT devices_floor_id_fkey FOREIGN KEY (floor_id) REFERENCES public.floors(id) ON DELETE SET NULL NOT VALID;


--
-- Name: devices devices_parent_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.devices
    ADD CONSTRAINT devices_parent_id_fkey FOREIGN KEY (parent_id) REFERENCES public.devices(id) ON DELETE SET NULL NOT VALID;


--
-- Name: devices devices_product_type_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.devices
    ADD CONSTRAINT devices_product_type_id_fkey FOREIGN KEY (device_type_id) REFERENCES public.product_types(id) ON DELETE SET NULL NOT VALID;


--
-- Name: devices devices_project_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.devices
    ADD CONSTRAINT devices_project_id_fkey FOREIGN KEY (project_id) REFERENCES public.projects(id) ON DELETE SET NULL NOT VALID;


--
-- Name: devices devices_system_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.devices
    ADD CONSTRAINT devices_system_id_fkey FOREIGN KEY (system_id) REFERENCES public.systems(id) ON DELETE SET NULL NOT VALID;


--
-- Name: driver_alarm_codes driver_alarm_codes_driver_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.driver_alarm_codes
    ADD CONSTRAINT driver_alarm_codes_driver_id_fkey FOREIGN KEY (driver_id) REFERENCES public.drivers(id) ON DELETE CASCADE NOT VALID;


--
-- Name: driver_params driver_params_driver_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.driver_params
    ADD CONSTRAINT driver_params_driver_id_fkey FOREIGN KEY (driver_id) REFERENCES public.drivers(id) ON DELETE CASCADE NOT VALID;


--
-- Name: driver_targets driver_targets_applied_driver_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.driver_targets
    ADD CONSTRAINT driver_targets_applied_driver_id_fkey FOREIGN KEY (applied_driver_id) REFERENCES public.drivers(id) ON DELETE SET NULL NOT VALID;


--
-- Name: driver_targets driver_targets_assigned_by_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.driver_targets
    ADD CONSTRAINT driver_targets_assigned_by_fkey FOREIGN KEY (assigned_by) REFERENCES public.users(id) ON DELETE SET NULL NOT VALID;


--
-- Name: driver_targets driver_targets_desired_driver_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.driver_targets
    ADD CONSTRAINT driver_targets_desired_driver_id_fkey FOREIGN KEY (desired_driver_id) REFERENCES public.drivers(id) ON DELETE RESTRICT NOT VALID;


--
-- Name: driver_targets driver_targets_edge_sa_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.driver_targets
    ADD CONSTRAINT driver_targets_edge_sa_id_fkey FOREIGN KEY (edge_sa_id) REFERENCES public.service_accounts(id) ON DELETE CASCADE NOT VALID;


--
-- Name: drivers drivers_uploaded_by_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.drivers
    ADD CONSTRAINT drivers_uploaded_by_fkey FOREIGN KEY (uploaded_by) REFERENCES public.users(id) ON DELETE SET NULL NOT VALID;


--
-- Name: users fk_users_work_unit; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT fk_users_work_unit FOREIGN KEY (work_unit_id) REFERENCES public.work_units(id) ON DELETE SET NULL NOT VALID;


--
-- Name: floors floors_area_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.floors
    ADD CONSTRAINT floors_area_id_fkey FOREIGN KEY (area_id) REFERENCES public.areas(id) ON DELETE CASCADE NOT VALID;


--
-- Name: floors floors_project_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.floors
    ADD CONSTRAINT floors_project_id_fkey FOREIGN KEY (project_id) REFERENCES public.projects(id) ON DELETE SET NULL NOT VALID;


--
-- Name: notifications notifications_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.notifications
    ADD CONSTRAINT notifications_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE NOT VALID;


--
-- Name: operation_logs operation_logs_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.operation_logs
    ADD CONSTRAINT operation_logs_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE SET NULL NOT VALID;


--
-- Name: patrol_checkins patrol_checkins_checkpoint_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.patrol_checkins
    ADD CONSTRAINT patrol_checkins_checkpoint_id_fkey FOREIGN KEY (checkpoint_id) REFERENCES public.patrol_checkpoints(id) ON DELETE SET NULL NOT VALID;


--
-- Name: patrol_checkins patrol_checkins_device_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.patrol_checkins
    ADD CONSTRAINT patrol_checkins_device_id_fkey FOREIGN KEY (device_id) REFERENCES public.devices(id) ON DELETE SET NULL NOT VALID;


--
-- Name: patrol_checkins patrol_checkins_exception_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.patrol_checkins
    ADD CONSTRAINT patrol_checkins_exception_id_fkey FOREIGN KEY (exception_id) REFERENCES public.patrol_exceptions(id) ON DELETE SET NULL NOT VALID;


--
-- Name: patrol_checkins patrol_checkins_personnel_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.patrol_checkins
    ADD CONSTRAINT patrol_checkins_personnel_id_fkey FOREIGN KEY (personnel_id) REFERENCES public.personnel(id) ON DELETE SET NULL NOT VALID;


--
-- Name: patrol_checkins patrol_checkins_task_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.patrol_checkins
    ADD CONSTRAINT patrol_checkins_task_id_fkey FOREIGN KEY (task_id) REFERENCES public.patrol_tasks(id) ON DELETE SET NULL NOT VALID;


--
-- Name: patrol_checkpoints patrol_checkpoints_area_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.patrol_checkpoints
    ADD CONSTRAINT patrol_checkpoints_area_id_fkey FOREIGN KEY (area_id) REFERENCES public.areas(id) ON DELETE SET NULL NOT VALID;


--
-- Name: patrol_checkpoints patrol_checkpoints_floor_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.patrol_checkpoints
    ADD CONSTRAINT patrol_checkpoints_floor_id_fkey FOREIGN KEY (floor_id) REFERENCES public.floors(id) ON DELETE SET NULL NOT VALID;


--
-- Name: patrol_checkpoints patrol_checkpoints_project_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.patrol_checkpoints
    ADD CONSTRAINT patrol_checkpoints_project_id_fkey FOREIGN KEY (project_id) REFERENCES public.projects(id) ON DELETE SET NULL NOT VALID;


--
-- Name: patrol_exceptions patrol_exceptions_area_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.patrol_exceptions
    ADD CONSTRAINT patrol_exceptions_area_id_fkey FOREIGN KEY (area_id) REFERENCES public.areas(id) ON DELETE SET NULL NOT VALID;


--
-- Name: patrol_exceptions patrol_exceptions_floor_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.patrol_exceptions
    ADD CONSTRAINT patrol_exceptions_floor_id_fkey FOREIGN KEY (floor_id) REFERENCES public.floors(id) ON DELETE SET NULL NOT VALID;


--
-- Name: patrol_exceptions patrol_exceptions_reporter_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.patrol_exceptions
    ADD CONSTRAINT patrol_exceptions_reporter_id_fkey FOREIGN KEY (reporter_id) REFERENCES public.personnel(id) ON DELETE SET NULL NOT VALID;


--
-- Name: patrol_exceptions patrol_exceptions_resolved_by_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.patrol_exceptions
    ADD CONSTRAINT patrol_exceptions_resolved_by_fkey FOREIGN KEY (resolved_by) REFERENCES public.users(id) ON DELETE SET NULL NOT VALID;


--
-- Name: patrol_exceptions patrol_exceptions_task_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.patrol_exceptions
    ADD CONSTRAINT patrol_exceptions_task_id_fkey FOREIGN KEY (task_id) REFERENCES public.patrol_tasks(id) ON DELETE SET NULL NOT VALID;


--
-- Name: patrol_plans patrol_plans_project_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.patrol_plans
    ADD CONSTRAINT patrol_plans_project_id_fkey FOREIGN KEY (project_id) REFERENCES public.projects(id) ON DELETE SET NULL NOT VALID;


--
-- Name: patrol_plans patrol_plans_route_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.patrol_plans
    ADD CONSTRAINT patrol_plans_route_id_fkey FOREIGN KEY (route_id) REFERENCES public.patrol_routes(id) ON DELETE CASCADE NOT VALID;


--
-- Name: patrol_route_points patrol_route_points_checkpoint_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.patrol_route_points
    ADD CONSTRAINT patrol_route_points_checkpoint_id_fkey FOREIGN KEY (checkpoint_id) REFERENCES public.patrol_checkpoints(id) ON DELETE CASCADE NOT VALID;


--
-- Name: patrol_route_points patrol_route_points_route_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.patrol_route_points
    ADD CONSTRAINT patrol_route_points_route_id_fkey FOREIGN KEY (route_id) REFERENCES public.patrol_routes(id) ON DELETE CASCADE NOT VALID;


--
-- Name: patrol_routes patrol_routes_project_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.patrol_routes
    ADD CONSTRAINT patrol_routes_project_id_fkey FOREIGN KEY (project_id) REFERENCES public.projects(id) ON DELETE SET NULL NOT VALID;


--
-- Name: patrol_tasks patrol_tasks_plan_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.patrol_tasks
    ADD CONSTRAINT patrol_tasks_plan_id_fkey FOREIGN KEY (plan_id) REFERENCES public.patrol_plans(id) ON DELETE SET NULL NOT VALID;


--
-- Name: patrol_tasks patrol_tasks_project_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.patrol_tasks
    ADD CONSTRAINT patrol_tasks_project_id_fkey FOREIGN KEY (project_id) REFERENCES public.projects(id) ON DELETE SET NULL NOT VALID;


--
-- Name: patrol_tasks patrol_tasks_route_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.patrol_tasks
    ADD CONSTRAINT patrol_tasks_route_id_fkey FOREIGN KEY (route_id) REFERENCES public.patrol_routes(id) ON DELETE CASCADE NOT VALID;


--
-- Name: personnel personnel_area_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.personnel
    ADD CONSTRAINT personnel_area_id_fkey FOREIGN KEY (area_id) REFERENCES public.areas(id) ON DELETE SET NULL NOT VALID;


--
-- Name: personnel personnel_bound_device_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.personnel
    ADD CONSTRAINT personnel_bound_device_id_fkey FOREIGN KEY (bound_device_id) REFERENCES public.devices(id) ON DELETE SET NULL NOT VALID;


--
-- Name: personnel personnel_floor_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.personnel
    ADD CONSTRAINT personnel_floor_id_fkey FOREIGN KEY (floor_id) REFERENCES public.floors(id) ON DELETE SET NULL NOT VALID;


--
-- Name: personnel personnel_project_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.personnel
    ADD CONSTRAINT personnel_project_id_fkey FOREIGN KEY (project_id) REFERENCES public.projects(id) ON DELETE SET NULL NOT VALID;


--
-- Name: project_contact_users project_contact_users_project_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.project_contact_users
    ADD CONSTRAINT project_contact_users_project_id_fkey FOREIGN KEY (project_id) REFERENCES public.projects(id) ON DELETE CASCADE NOT VALID;


--
-- Name: project_contact_users project_contact_users_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.project_contact_users
    ADD CONSTRAINT project_contact_users_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE NOT VALID;


--
-- Name: project_engineering_users project_engineering_users_project_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.project_engineering_users
    ADD CONSTRAINT project_engineering_users_project_id_fkey FOREIGN KEY (project_id) REFERENCES public.projects(id) ON DELETE CASCADE NOT VALID;


--
-- Name: project_engineering_users project_engineering_users_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.project_engineering_users
    ADD CONSTRAINT project_engineering_users_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE NOT VALID;


--
-- Name: project_maintenance_users project_maintenance_users_project_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.project_maintenance_users
    ADD CONSTRAINT project_maintenance_users_project_id_fkey FOREIGN KEY (project_id) REFERENCES public.projects(id) ON DELETE CASCADE NOT VALID;


--
-- Name: project_maintenance_users project_maintenance_users_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.project_maintenance_users
    ADD CONSTRAINT project_maintenance_users_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE NOT VALID;


--
-- Name: projects projects_engineering_unit_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.projects
    ADD CONSTRAINT projects_engineering_unit_id_fkey FOREIGN KEY (engineering_unit_id) REFERENCES public.work_units(id) ON DELETE SET NULL NOT VALID;


--
-- Name: projects projects_operating_unit_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.projects
    ADD CONSTRAINT projects_operating_unit_id_fkey FOREIGN KEY (operating_unit_id) REFERENCES public.work_units(id) ON DELETE SET NULL NOT VALID;


--
-- Name: recordings recordings_device_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.recordings
    ADD CONSTRAINT recordings_device_id_fkey FOREIGN KEY (device_id) REFERENCES public.devices(id) ON DELETE SET NULL NOT VALID;


--
-- Name: recordings recordings_personnel_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.recordings
    ADD CONSTRAINT recordings_personnel_id_fkey FOREIGN KEY (personnel_id) REFERENCES public.personnel(id) ON DELETE SET NULL NOT VALID;


--
-- Name: recordings recordings_project_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.recordings
    ADD CONSTRAINT recordings_project_id_fkey FOREIGN KEY (project_id) REFERENCES public.projects(id) ON DELETE SET NULL NOT VALID;


--
-- Name: service_accounts service_accounts_project_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.service_accounts
    ADD CONSTRAINT service_accounts_project_id_fkey FOREIGN KEY (project_id) REFERENCES public.projects(id) NOT VALID;


--
-- Name: systems systems_project_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.systems
    ADD CONSTRAINT systems_project_id_fkey FOREIGN KEY (project_id) REFERENCES public.projects(id) ON DELETE CASCADE NOT VALID;


--
-- Name: talkie_reports talkie_reports_device_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.talkie_reports
    ADD CONSTRAINT talkie_reports_device_id_fkey FOREIGN KEY (device_id) REFERENCES public.devices(id) ON DELETE SET NULL NOT VALID;


--
-- Name: talkie_reports talkie_reports_project_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.talkie_reports
    ADD CONSTRAINT talkie_reports_project_id_fkey FOREIGN KEY (project_id) REFERENCES public.projects(id) ON DELETE SET NULL NOT VALID;


--
-- Name: user_login_logs user_login_logs_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.user_login_logs
    ADD CONSTRAINT user_login_logs_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE SET NULL NOT VALID;


--
-- Name: work_order_alarm_items work_order_alarm_items_alarm_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.work_order_alarm_items
    ADD CONSTRAINT work_order_alarm_items_alarm_id_fkey FOREIGN KEY (alarm_id) REFERENCES public.alarms(id) ON DELETE SET NULL NOT VALID;


--
-- Name: work_order_alarm_items work_order_alarm_items_device_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.work_order_alarm_items
    ADD CONSTRAINT work_order_alarm_items_device_id_fkey FOREIGN KEY (device_id) REFERENCES public.devices(id) ON DELETE SET NULL NOT VALID;


--
-- Name: work_order_alarm_items work_order_alarm_items_order_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.work_order_alarm_items
    ADD CONSTRAINT work_order_alarm_items_order_id_fkey FOREIGN KEY (order_id) REFERENCES public.work_orders(id) ON DELETE CASCADE NOT VALID;


--
-- Name: work_order_history work_order_history_order_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.work_order_history
    ADD CONSTRAINT work_order_history_order_id_fkey FOREIGN KEY (order_id) REFERENCES public.work_orders(id) ON DELETE CASCADE NOT VALID;


--
-- Name: work_order_maintenance_items work_order_maintenance_items_order_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.work_order_maintenance_items
    ADD CONSTRAINT work_order_maintenance_items_order_id_fkey FOREIGN KEY (order_id) REFERENCES public.work_orders(id) ON DELETE CASCADE NOT VALID;


--
-- Name: work_orders work_orders_project_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.work_orders
    ADD CONSTRAINT work_orders_project_id_fkey FOREIGN KEY (project_id) REFERENCES public.projects(id) ON DELETE SET NULL NOT VALID;


--
-- Name: work_units work_units_parent_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.work_units
    ADD CONSTRAINT work_units_parent_id_fkey FOREIGN KEY (parent_id) REFERENCES public.work_units(id) ON DELETE SET NULL NOT VALID;


--
-- PostgreSQL database dump complete
--

