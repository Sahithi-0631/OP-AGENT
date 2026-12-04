-- Pan-India Zero-Wait Hospital OP & Doctor Availability AI Agent
-- Supabase Free-Tier Compatible PostgreSQL Schema

create extension if not exists "pgcrypto";

-- 1. HOSPITALS TABLE
create table if not exists public.hospitals (
    id uuid primary key default gen_random_uuid(),
    name text not null,
    branch_name text not null,
    city text not null,
    state text not null,
    address text not null,
    phone text not null,
    is_partner_network boolean not null default true,
    google_place_id text,
    created_at timestamptz not null default now(),
    unique (name, branch_name, city)
);

create index if not exists idx_hospitals_city on public.hospitals (lower(city));
create index if not exists idx_hospitals_name_city on public.hospitals (lower(name), lower(city));

-- 2. DOCTORS TABLE
create table if not exists public.doctors (
    id uuid primary key default gen_random_uuid(),
    hospital_id uuid not null references public.hospitals(id) on delete cascade,
    full_name text not null,
    specialty text not null,
    qualification text not null,
    consultation_fee_inr integer not null default 500,
    avg_consult_minutes integer not null default 10,
    is_available_today boolean not null default true,
    doctor_arrived boolean not null default false,
    arrived_at timestamptz,
    op_start_time text not null default '09:30 AM',
    current_serving_token integer not null default 0,
    last_issued_token integer not null default 0,
    updated_at timestamptz not null default now()
);

create index if not exists idx_doctors_hospital on public.doctors (hospital_id);
create index if not exists idx_doctors_specialty on public.doctors (lower(specialty));

-- 3. OP_BOOKINGS TABLE
create table if not exists public.op_bookings (
    id uuid primary key default gen_random_uuid(),
    booking_code text not null unique,
    patient_name text not null,
    patient_phone text not null,
    patient_city text not null default 'Kurnool',
    telegram_chat_id text,
    hospital_id uuid references public.hospitals(id) on delete set null,
    doctor_id uuid references public.doctors(id) on delete set null,
    hospital_name text not null,
    hospital_city text not null,
    hospital_phone text,
    doctor_name text not null,
    specialty text not null,
    booking_tier text not null check (booking_tier in ('tier1_network', 'tier2_external')),
    op_token integer not null,
    status text not null default 'confirmed' check (status in ('confirmed', 'in_queue', 'completed', 'cancelled')),
    external_call_sid text,
    external_call_transcript text,
    intercity_confirm_sent boolean not null default false,
    doctor_arrival_alert_sent boolean not null default false,
    leave_home_alert_sent boolean not null default false,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create index if not exists idx_bookings_status on public.op_bookings (status);
create index if not exists idx_bookings_doctor on public.op_bookings (doctor_id);
create index if not exists idx_bookings_patient_city on public.op_bookings (lower(patient_city));

-- 4. NOTIFICATIONS TABLE
create table if not exists public.notifications (
    id uuid primary key default gen_random_uuid(),
    booking_id uuid not null references public.op_bookings(id) on delete cascade,
    notification_type text not null check (
        notification_type in (
            'leave_home_now',
            'op_confirmed_intercity',
            'doctor_arrived_intercity',
            'tier2_call_verified'
        )
    ),
    title text not null,
    message text not null,
    channel text not null default 'in_app+telegram',
    telegram_delivered boolean not null default false,
    is_read boolean not null default false,
    created_at timestamptz not null default now(),
    unique (booking_id, notification_type)
);

create index if not exists idx_notifications_unread on public.notifications (is_read, created_at desc);

-- 5. ATOMIC OP TOKEN ISSUANCE RPC (Tier 1)
create or replace function public.issue_op_token(
    p_doctor_id uuid,
    p_patient_name text,
    p_patient_phone text,
    p_patient_city text,
    p_telegram_chat_id text default null
)
returns public.op_bookings
language plpgsql
as $$
declare
    v_doctor public.doctors%rowtype;
    v_hospital public.hospitals%rowtype;
    v_next_token integer;
    v_booking_code text;
    v_booking public.op_bookings%rowtype;
begin
    -- Lock doctor row so concurrent requests get collision-free sequential OP tokens
    select * into v_doctor
    from public.doctors
    where id = p_doctor_id
    for update;

    if not found then
        raise exception 'Doctor not found';
    end if;

    if not v_doctor.is_available_today then
        raise exception 'Doctor is not available for OP today';
    end if;

    select * into v_hospital
    from public.hospitals
    where id = v_doctor.hospital_id;

    v_next_token := v_doctor.last_issued_token + 1;

    update public.doctors
    set last_issued_token = v_next_token,
        updated_at = now()
    where id = p_doctor_id;

    v_booking_code := 'OP-' || upper(substr(replace(gen_random_uuid()::text, '-', ''), 1, 6));

    insert into public.op_bookings (
        booking_code,
        patient_name,
        patient_phone,
        patient_city,
        telegram_chat_id,
        hospital_id,
        doctor_id,
        hospital_name,
        hospital_city,
        hospital_phone,
        doctor_name,
        specialty,
        booking_tier,
        op_token,
        status
    ) values (
        v_booking_code,
        p_patient_name,
        p_patient_phone,
        p_patient_city,
        p_telegram_chat_id,
        v_hospital.id,
        v_doctor.id,
        v_hospital.name || ' (' || v_hospital.branch_name || ')',
        v_hospital.city,
        v_hospital.phone,
        v_doctor.full_name,
        v_doctor.specialty,
        'tier1_network',
        v_next_token,
        'confirmed'
    )
    returning * into v_booking;

    return v_booking;
end;
$$;
