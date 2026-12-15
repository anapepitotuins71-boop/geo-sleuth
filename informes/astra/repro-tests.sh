set -eu
echo "A01 uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_overpass_http_and_schema"
uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_overpass_http_and_schema
echo "A01 uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_overpass_bad_cache"
uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_overpass_bad_cache
echo "A01 uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_overpass_partial_not_reused_silently"
uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_overpass_partial_not_reused_silently
echo "A02 uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_lookup_services_missing_schema"
uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_lookup_services_missing_schema
echo "A02 uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_unknown_poi_source"
uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_unknown_poi_source
echo "A03 uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_bad_coordinates_or_malformed_list"
uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_bad_coordinates_or_malformed_list
echo "A04 uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_refresh_failed_replace"
uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_refresh_failed_replace
echo "A04 uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_refresh_preserves_previous_table"
uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_refresh_preserves_previous_table
echo "A05 uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_gsv_curl_error_even_with_body"
uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_gsv_curl_error_even_with_body
echo "A06 uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_gsv_corrupt_success_body"
uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_gsv_corrupt_success_body
echo "A06 uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_coverage_corrupt_row_not_cached"
uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_coverage_corrupt_row_not_cached
echo "A07 uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_baidu_error_despite_null_payload"
uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_baidu_error_despite_null_payload
echo "A08 uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_wrong_size_render"
uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_wrong_size_render
echo "A08 uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_wrong_size_tile"
uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_wrong_size_tile
echo "A08 uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_incomplete_sheet"
uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_incomplete_sheet
echo "A09 uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_transparent_tile_and_panorama"
uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_transparent_tile_and_panorama
echo "A10 uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_stale_cache_warns"
uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_stale_cache_warns
echo "A11 uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_render_cache_preserves_tenths"
uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_render_cache_preserves_tenths
echo "A12 uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_no_blank_polar_fetch"
uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_no_blank_polar_fetch
echo "A12 uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_polar_padding_separate_from_failures"
uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_polar_padding_separate_from_failures
echo "A13 uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_cover_spacing_is_in_metres"
uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_cover_spacing_is_in_metres
echo "A14 uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_revimg_unusable_page"
uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_revimg_unusable_page
echo "A15 uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_failed_search_never_votes"
uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_failed_search_never_votes
echo "A16 uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_revimg_does_not_claim_previous_screenshot"
uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_revimg_does_not_claim_previous_screenshot
echo "A17 uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_intake_reused_output_isolated"
uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_intake_reused_output_isolated
echo "A17 uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_error_page_cannot_supply_keyword_links"
uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_error_page_cannot_supply_keyword_links
echo "A18 uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_board_ingest_failure_is_reported"
uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_board_ingest_failure_is_reported
echo "A19 uv run skills/orbis-terrae/tests/test_measure.py Survey.test_isolated_transition_is_not_level_evidence"
uv run skills/orbis-terrae/tests/test_measure.py Survey.test_isolated_transition_is_not_level_evidence
echo "A20 uv run skills/orbis-terrae/tests/test_extremes.py Wrap.test_grid_and_cost"
uv run skills/orbis-terrae/tests/test_extremes.py Wrap.test_grid_and_cost
echo "A20 uv run skills/orbis-terrae/tests/test_extremes.py Wrap.test_mosaic_crosses_both_ways"
uv run skills/orbis-terrae/tests/test_extremes.py Wrap.test_mosaic_crosses_both_ways
echo "A20 uv run skills/orbis-terrae/tests/test_extremes.py Wrap.test_sheet_wrap"
uv run skills/orbis-terrae/tests/test_extremes.py Wrap.test_sheet_wrap
echo "A21 uv run skills/orbis-terrae/tests/test_extremes.py Wrap.test_relation_crossing"
uv run skills/orbis-terrae/tests/test_extremes.py Wrap.test_relation_crossing
echo "A21 uv run skills/orbis-terrae/tests/test_extremes.py Wrap.test_seat_near_date_line"
uv run skills/orbis-terrae/tests/test_extremes.py Wrap.test_seat_near_date_line
echo "A22 uv run skills/orbis-terrae/tests/test_extremes.py BoardAndPose.test_board_crossing_extent"
uv run skills/orbis-terrae/tests/test_extremes.py BoardAndPose.test_board_crossing_extent
echo "A22 uv run skills/orbis-terrae/tests/test_extremes.py BoardAndPose.test_coverage_cannot_exclude_other_hemisphere"
uv run skills/orbis-terrae/tests/test_extremes.py BoardAndPose.test_coverage_cannot_exclude_other_hemisphere
echo "A22 uv run skills/orbis-terrae/tests/test_extremes.py BoardAndPose.test_import_date_line"
uv run skills/orbis-terrae/tests/test_extremes.py BoardAndPose.test_import_date_line
echo "A23 uv run skills/orbis-terrae/tests/test_extremes.py Sampling.test_osm_short_route"
uv run skills/orbis-terrae/tests/test_extremes.py Sampling.test_osm_short_route
echo "A23 uv run skills/orbis-terrae/tests/test_extremes.py Sampling.test_osm_cluster_at_date_line"
uv run skills/orbis-terrae/tests/test_extremes.py Sampling.test_osm_cluster_at_date_line
echo "A23 uv run skills/orbis-terrae/tests/test_extremes.py Sampling.test_osm_along"
uv run skills/orbis-terrae/tests/test_extremes.py Sampling.test_osm_along
echo "A23 uv run skills/orbis-terrae/tests/test_extremes.py Sampling.test_terrain_short_route"
uv run skills/orbis-terrae/tests/test_extremes.py Sampling.test_terrain_short_route
echo "A24 uv run skills/orbis-terrae/tests/test_extremes.py Sampling.test_step_must_advance"
uv run skills/orbis-terrae/tests/test_extremes.py Sampling.test_step_must_advance
echo "A25 uv run skills/orbis-terrae/tests/test_extremes.py Sampling.test_dem_does_not_extrapolate"
uv run skills/orbis-terrae/tests/test_extremes.py Sampling.test_dem_does_not_extrapolate
echo "A25 uv run skills/orbis-terrae/tests/test_extremes.py Sampling.test_xyz_fetch_wrap"
uv run skills/orbis-terrae/tests/test_extremes.py Sampling.test_xyz_fetch_wrap
echo "A25 uv run skills/orbis-terrae/tests/test_extremes.py Sampling.test_unsupported_terrain_box_rejected"
uv run skills/orbis-terrae/tests/test_extremes.py Sampling.test_unsupported_terrain_box_rejected
echo "A26 uv run skills/orbis-terrae/tests/test_extremes.py Clock.test_compass_offsets_and_seconds"
uv run skills/orbis-terrae/tests/test_extremes.py Clock.test_compass_offsets_and_seconds
echo "A26 uv run skills/orbis-terrae/tests/test_extremes.py Clock.test_pos_timestamp_not_truncated"
uv run skills/orbis-terrae/tests/test_extremes.py Clock.test_pos_timestamp_not_truncated
echo "A27 uv run skills/orbis-terrae/tests/test_extremes.py Clock.test_overlay_tracks_a_local_day"
uv run skills/orbis-terrae/tests/test_extremes.py Clock.test_overlay_tracks_a_local_day
echo "A28 uv run skills/orbis-terrae/tests/test_extremes.py Clock.test_near_zenith_direction_methods"
uv run skills/orbis-terrae/tests/test_extremes.py Clock.test_near_zenith_direction_methods
echo "A29 uv run skills/orbis-terrae/tests/test_extremes.py BoardAndPose.test_nonzero_fixed_roll"
uv run skills/orbis-terrae/tests/test_extremes.py BoardAndPose.test_nonzero_fixed_roll
echo "A30 uv run skills/orbis-terrae/tests/test_extremes.py BoardAndPose.test_duplicate_names_do_not_overwrite_diagnostics"
uv run skills/orbis-terrae/tests/test_extremes.py BoardAndPose.test_duplicate_names_do_not_overwrite_diagnostics
echo "A30 uv run skills/orbis-terrae/tests/test_extremes.py BoardAndPose.test_swapped_controls_warning_in_saved_solution"
uv run skills/orbis-terrae/tests/test_extremes.py BoardAndPose.test_swapped_controls_warning_in_saved_solution
echo "A31 uv run skills/orbis-terrae/tests/test_extremes.py BoardAndPose.test_no_robust_exclusion_without_redundancy"
uv run skills/orbis-terrae/tests/test_extremes.py BoardAndPose.test_no_robust_exclusion_without_redundancy
echo "A31 uv run skills/orbis-terrae/tests/test_extremes.py BoardAndPose.test_invalid_candidate_does_not_get_a_robust_score"
uv run skills/orbis-terrae/tests/test_extremes.py BoardAndPose.test_invalid_candidate_does_not_get_a_robust_score
echo "A32 uv run skills/orbis-terrae/tests/test_extremes.py BoardAndPose.test_noise_requires_physical_units"
uv run skills/orbis-terrae/tests/test_extremes.py BoardAndPose.test_noise_requires_physical_units
echo "A33 uv run --python 3.10 skills/orbis-terrae/tests/test_measure.py"
uv run --python 3.10 skills/orbis-terrae/tests/test_measure.py
echo "A34 uv run --python 3.10 skills/orbis-terrae/tests/test_extremes.py Clock.test_pos_timestamp_not_truncated"
uv run --python 3.10 skills/orbis-terrae/tests/test_extremes.py Clock.test_pos_timestamp_not_truncated
echo "A35 uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_refresh_truncated_document_with_parsed_rows"
uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_refresh_truncated_document_with_parsed_rows
echo "A36 uv run skills/orbis-terrae/tests/test_osint.py Consistency.test_bad_offset_minutes"
uv run skills/orbis-terrae/tests/test_osint.py Consistency.test_bad_offset_minutes
echo "A37 uv run skills/orbis-terrae/tests/test_osint.py Consistency.test_impossible_gps_time"
uv run skills/orbis-terrae/tests/test_osint.py Consistency.test_impossible_gps_time
echo "A38 uv run skills/orbis-terrae/tests/test_osint.py Provenance.test_empty_file_never_releases_city"
uv run skills/orbis-terrae/tests/test_osint.py Provenance.test_empty_file_never_releases_city
echo "A39 uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_doctor_checks_mirrors_after_status_failure"
uv run skills/orbis-terrae/tests/test_service_integrity.py Integrity.test_doctor_checks_mirrors_after_status_failure
