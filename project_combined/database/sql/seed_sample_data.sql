-- =============================================================================
-- seed_sample_data.sql
-- Realistic sample dataset for local development / demos. Safe to re-run
-- (guards against duplicate emails/slugs).
-- =============================================================================

BEGIN;

DO $$
DECLARE
    v_admin_id     UUID;
    v_manager_id   UUID;
    v_creator_id   UUID;
    v_role_admin   UUID;
    v_role_manager UUID;
    v_role_member  UUID;
    v_project_id   UUID;
    v_upload_id    UUID;
    v_content_id   UUID;
    v_sub_id       UUID;
    v_invoice_id   UUID;
BEGIN
    SELECT id INTO v_role_admin   FROM roles WHERE name = 'admin';
    SELECT id INTO v_role_manager FROM roles WHERE name = 'manager';
    SELECT id INTO v_role_member  FROM roles WHERE name = 'member';

    -- Users
    INSERT INTO users (id, email, password_hash, full_name, is_active, is_verified)
    VALUES (gen_random_uuid(), 'ava.admin@repurpose.ai', crypt('Admin123!', gen_salt('bf')), 'Ava Thompson', TRUE, TRUE)
    ON CONFLICT (email) DO NOTHING
    RETURNING id INTO v_admin_id;
    SELECT id INTO v_admin_id FROM users WHERE email = 'ava.admin@repurpose.ai';

    INSERT INTO users (id, email, password_hash, full_name, is_active, is_verified)
    VALUES (gen_random_uuid(), 'marcus.manager@repurpose.ai', crypt('Manager123!', gen_salt('bf')), 'Marcus Lee', TRUE, TRUE)
    ON CONFLICT (email) DO NOTHING;
    SELECT id INTO v_manager_id FROM users WHERE email = 'marcus.manager@repurpose.ai';

    INSERT INTO users (id, email, password_hash, full_name, is_active, is_verified)
    VALUES (gen_random_uuid(), 'creator1@repurpose.ai', crypt('Creator123!', gen_salt('bf')), 'Priya Nair', TRUE, TRUE)
    ON CONFLICT (email) DO NOTHING;
    SELECT id INTO v_creator_id FROM users WHERE email = 'creator1@repurpose.ai';

    -- Role assignments
    INSERT INTO user_roles (user_id, role_id) VALUES (v_admin_id, v_role_admin) ON CONFLICT DO NOTHING;
    INSERT INTO user_roles (user_id, role_id) VALUES (v_manager_id, v_role_manager) ON CONFLICT DO NOTHING;
    INSERT INTO user_roles (user_id, role_id) VALUES (v_creator_id, v_role_member) ON CONFLICT DO NOTHING;

    -- Project + collaborator
    INSERT INTO projects (id, owner_id, name, slug, status)
    VALUES (gen_random_uuid(), v_creator_id, 'Q1 Product Launch', 'q1-product-launch', 'active')
    ON CONFLICT (owner_id, slug) DO NOTHING
    RETURNING id INTO v_project_id;
    SELECT id INTO v_project_id FROM projects WHERE owner_id = v_creator_id AND slug = 'q1-product-launch';

    INSERT INTO project_collaborators (project_id, user_id, role, accepted_at)
    VALUES (v_project_id, v_manager_id, 'editor', clock_timestamp())
    ON CONFLICT DO NOTHING;

    -- Upload
    INSERT INTO uploads (id, project_id, user_id, original_filename, storage_path, mime_type, file_size_bytes, duration_seconds, status)
    VALUES (gen_random_uuid(), v_project_id, v_creator_id, 'launch_keynote.mp4', '/media/launch_keynote.mp4', 'video/mp4', 245_000_000, 632.5, 'ready')
    RETURNING id INTO v_upload_id;

    -- Generated content (caption) + its 1:1 subtype row
    INSERT INTO generated_content (id, upload_id, user_id, content_type, status, ai_provider, ai_model, tokens_used, processing_ms)
    VALUES (gen_random_uuid(), v_upload_id, v_creator_id, 'caption', 'completed', 'openai', 'gpt-4o-mini', 210, 1450)
    RETURNING id INTO v_content_id;

    INSERT INTO captions (generated_content_id, platform, caption_text, tone)
    VALUES (v_content_id, 'instagram', 'We just shipped the feature you have been asking for all year. Link in bio. 🚀', 'energetic');

    -- Subscription + invoice
    INSERT INTO subscriptions (id, user_id, plan_code, status, current_period_start, current_period_end, payment_provider_id)
    VALUES (gen_random_uuid(), v_creator_id, 'pro', 'active', date_trunc('month', now()), date_trunc('month', now()) + interval '1 month', 'sub_mock_12345')
    RETURNING id INTO v_sub_id;

    INSERT INTO invoices (id, subscription_id, user_id, invoice_number, amount_due, amount_paid, status, due_date, paid_at)
    VALUES (gen_random_uuid(), v_sub_id, v_creator_id, 'INV-2026-0001', 49.00, 49.00, 'paid', CURRENT_DATE, clock_timestamp())
    RETURNING id INTO v_invoice_id;

    INSERT INTO payments (id, user_id, invoice_id, amount, status, payment_method, provider_transaction_id)
    VALUES (gen_random_uuid(), v_creator_id, v_invoice_id, 49.00, 'succeeded', 'card', 'txn_mock_98765');

    -- Notification + feedback + analytics event
    INSERT INTO notifications (user_id, type, title, message)
    VALUES (v_creator_id, 'job_completed', 'Caption ready', 'Your Instagram caption for launch_keynote.mp4 is ready.');

    INSERT INTO feedback (user_id, generated_content_id, rating, comment, category)
    VALUES (v_creator_id, v_content_id, 5, 'Nailed the tone on the first try.', 'quality');

    INSERT INTO analytics (user_id, project_id, generated_content_id, metric_name, metric_value)
    VALUES (v_creator_id, v_project_id, v_content_id, 'generation_completed', 1);

    RAISE NOTICE 'Seed complete. Admin: ava.admin@repurpose.ai / Admin123!  Manager: marcus.manager@repurpose.ai / Manager123!  Creator: creator1@repurpose.ai / Creator123!';
END $$;

COMMIT;
