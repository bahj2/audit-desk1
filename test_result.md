#====================================================================================================
# Testing Protocol — DO NOT EDIT this section
#====================================================================================================
# 1. Main agent MUST read & update this file before invoking any testing sub-agent.
# 2. Test BACKEND first via deep_testing_backend_v2. Only test FRONTEND after explicit user approval.
# 3. NEVER edit the "Testing Protocol" block. Keep edits minimal.
# 4. After a sub-agent runs, read its findings here before acting. Do not re-fix what it already fixed.
#
# Incorporate User Feedback:
# - When the user reports an issue, reproduce it before fixing. Trace the root cause.
# - Respect prior design decisions noted in /app/memory/PRD.md (e.g. "canvas speed is source of truth").
#====================================================================================================

user_problem_statement: |
  VoxiDub.AI — AI video/audio dubbing platform. Current task: add an opt-in "Auto-Sync Timing"
  feature so dubbed (translated) lines fit their original time slots. Must NOT force-compress audio
  (the user previously asked to stop auto-compression). Instead it fills the existing per-segment
  `speed` slider (the "single source of truth"), which the user can then review/tweak before generating.

backend:
  - task: "Auto-Sync Timing endpoint POST /api/projects/{id}/auto-sync-timing"
    implemented: true
    working: true
    file: "/app/backend/server.py"
    stuck_count: 0
    priority: "high"
    needs_retesting: false
    status_history:
      - working: "NA"
        agent: "main"
        comment: |
          New endpoint. Measures each segment's natural spoken length via FREE Edge TTS (target-language
          voice), computes the per-segment speed needed to fit the slot (gap to next line), clamps to
          [min_speed..max_speed] (defaults 1.0..1.8, headroom 0.97), writes seg["speed"], sets
          audio_mix_dirty, and returns {status, total_segments, adjusted, sped_up, segments, details}.
          Optional JSON body: {max_speed, min_speed, headroom, use_gap}. Requires Bearer auth.
          Smoke-tested manually: seg with long Khmer text -> speed 1.8 (capped); short lines -> 1.0;
          custom max_speed=2.5 respected; persistence + audio_mix_dirty verified.
      - working: true
        agent: "testing"
        comment: |
          Comprehensive testing completed. All 6 test cases PASSED:
          1. ✅ No auth header -> HTTP 401 (correct)
          2. ✅ Unknown project ID with valid auth -> HTTP 404 (correct)
          3. ✅ Default body {} -> HTTP 200, status=ok, total_segments=3, seg0 speed=1.0, seg1 speed=1.8 (clamped), seg2 speed=1.0, sped_up=1 (correct)
          4. ✅ Custom body {max_speed: 2.5} -> seg1 speed=2.5 (correctly exceeds default 1.8 cap)
          5. ✅ Persistence verified: segments[].speed updated in DB, audio_mix_dirty=true (verified via GET API and direct MongoDB query)
          6. ✅ Empty segments -> HTTP 400 (correct error handling)
          
          Edge TTS network dependency working correctly. Response times: ~0.9s per call (fast).
          All response structures correct with required fields: status, total_segments, adjusted, sped_up, segments, details.
          Endpoint is production-ready.

frontend:
  - task: "Auto-Sync Timing button in editor"
    implemented: true
    working: "NA"
    file: "/app/frontend/src/components/Editor.jsx"
    stuck_count: 0
    priority: "high"
    needs_retesting: true
    status_history:
      - working: "NA"
        agent: "main"
        comment: |
          Built. Added autoSyncTiming() calling POST /auto-sync-timing, and a sky-blue
          "🪄 Auto-Sync Timing (fit dub to original)" button above "Generate Audio (Smart)".
          Also fixed a pre-existing display bug: per-segment SPEED <select> compared numeric
          speeds as strings (showed 0.5x for value 1.0) — added fmtSpeed() normalizer and
          expanded options to 0.1 steps (0.5–2.0). Self-verified via screenshot: before=1.0x,
          after clicking, the long Khmer line shows 1.8x (amber), others stay 1.0x. Awaiting
          user decision on automated frontend testing.

metadata:
  created_by: "main_agent"
  version: "1.0"
  test_sequence: 0
  run_ui: false

test_plan:
  current_focus:
    - "Auto-Sync Timing endpoint POST /api/projects/{id}/auto-sync-timing"
  stuck_tasks: []
  test_all: false
  test_priority: "current_focus"

agent_communication:
  - agent: "main"
    message: |
      Please test ONLY the new backend endpoint: POST /api/projects/{project_id}/auto-sync-timing.
      Auth: header `Authorization: Bearer test_session_autosync_001` (seeded). Test project:
      `proj-autosync-001` (km, 3 segments; index 1 overflows a 2s slot). Re-seed if needed:
      `python /app/scripts/seed_autosync_test.py`.
      Verify:
        1) 401 without auth.
        2) 404 for a project that doesn't belong to the user / unknown project id.
        3) Default body {} -> status ok, total_segments=3; seg1 speed clamped to 1.8; seg0/seg2 speed 1.0;
           response has details[] with natural_ms/available_ms/speed.
        4) Custom body {"max_speed":2.5} -> seg1 speed 2.5.
        5) Persistence: project's segments[].speed updated in DB and audio_mix_dirty=true.
        6) Edge case: a project with empty segments -> 400.
      Do NOT test other endpoints. Do not modify the Testing Protocol block.
  - agent: "testing"
    message: |
      ✅ TESTING COMPLETE - All 6 test cases PASSED (6/6)
      
      The Auto-Sync Timing endpoint is fully functional and production-ready:
      - Auth validation working correctly (401 for missing auth, 404 for unknown projects)
      - Core logic working: measures natural speech length via Edge TTS, computes speed adjustments
      - Speed clamping working: default max_speed=1.8 respected, custom max_speed honored
      - Persistence working: segments[].speed updated in DB, audio_mix_dirty flag set correctly
      - Error handling working: empty segments return 400
      - Edge TTS network dependency stable (response times ~0.9s)
      - All response structures correct with required fields
      
      No issues found. Ready for frontend integration.
