# LISAthon-ADAPT 2026 예선 풀이 (팀 로그아웃)

2026-12-12 LISAthon-ADAPT 2026 CTF 온라인 예선에서 직접 푼 문제의 writeup과 풀이 스크립트를 정리한 저장소다.

- 문제마다 `분야/문제/README.md`가 writeup이고, PC에서 푼 문제는 같은 폴더에 직접 짠 풀이 스크립트가 함께 있다.
- 클라우드에서 푼 문제는 writeup 본문에 풀이 스크립트와 출력이 들어 있다.
- writeup의 "원본 기록" 경로(`web/.../notes.md`, `work/<문제>/` 등)는 작업 폴더 기준이며 이 저장소에는 넣지 않았다.
- 넣지 않은 것: 주최 측 배포 파일(바이너리, pcap, IQ 캡처, 키, libc, 배포 클라이언트), IDA 데이터베이스, 세션·쿠키가 남은 로그와 캡처, 팀원이 쓴 writeup과 합본 PDF.
- 일부 문제는 자동 풀이기를 노린 가짜 플래그가 있었다. 각 writeup 맨 위 플래그가 진짜이고, 미끼는 본문에 따로 적었다.

문제 62개 (PC 24개, 클라우드 38개).


## Web

| 문제 | 대회 분류 / 점수 | 풀이 환경 | 플래그 |
|---|---|---|---|
| [Cancel Culture](web/cancel_culture/) | Web(fin) / 123 | PC | `LISATHON{r3fund_b3f0r3_r3pr1c3_s1l3nt_c4ptur3_f41l}` |
| [CareLink](web/carelink/) | Web / 209 | PC | `LISATHON{healthcare_86b0855b38742b40c2653b35}` |
| [HL7 Smuggler](web/hl7_smuggler/) | Web / 246 | PC | `LISATHON{hl7_3sc4p3_s3gm3nt_1nj3ct10n}` |
| [Integer Boundary](web/integer_boundary/) | Web(fin) / 319 | PC | `LISATHON{int32_tru8cati0n_bYp4ss3d_th3_AI_r1sk_g4te}` |
| [Netting Never Sleeps](web/netting_never_sleeps/) | Web(fin) / 235 | PC | `LISATHON{c4nc3l_1n_th3_pr0c3ss1ng_w1nd0w}` |
| [Playbook Trap](web/playbook_trap/) | Web / 400 | PC | `LISATHON{the_real_bug_was_a_debug_leak_not_the_ssti_you_were_sold_9d2e}` |
| [Poll Vault](web/poll_vault/) | Web(fin) / 333 | PC | `LISATHON{uuidv1_d3v1c3_c0d3_pr3d1ct10n}` |
| [Reserve Price](web/reserve_price/) | Web / 300 | PC | `LISATHON{r3d4ct3d_but_st1ll_s0rt3d}` |
| [Scope Creep](web/scope_creep/) | Web / 400 | PC | `LISATHON{read_the_scope_not_the_surface_a1b2c3d4}` |
| [Triangular Debt](web/triangular_debt/) | Web(fin) / 235 | PC | `LISATHON{1d0r_k1t_un4uth0r1z3d_r4t3_tr14ngl3}` |
| [VoltGo](web/voltgo/) | Web(mob) / 56 | PC | `LISATHON{id0r_ch4rg1ng_st4t10n_l34k}` |

## Crypto

| 문제 | 대회 분류 / 점수 | 풀이 환경 | 플래그 |
|---|---|---|---|
| [Break Glass](crypto/break_glass/) | med / crypto-forensics, 492점 | 클라우드 | `LISATHON{0ld_b4ckups_m4k3_g00d_kn0wn_pl41nt3xt}` |
| [Cube Root of Trust](crypto/cube_root_of_trust/) | Crypto(mob) / 266 | PC | `LISATHON{rs4_3_3_bl31ch3nb4ch3r_0t4_f0rg3ry}` |
| [Decoy In The Clear](crypto/decoy_in_the_clear/) | Crypto, 262점 | 클라우드 | `LISATHON{reused_keystream_xors_out_read_the_other_frame_c92a}` |
| [Nonce Sense](crypto/nonce_sense/) | Crypto, 481점 | 클라우드 | `LISATHON{h1dd3n_number_problem_lattice_r3duc3d_the_biased_nonces_7c4a}` |
| [Odd Frame](crypto/odd_frame/) | Crypto / 400 | PC | `LISATHON{l0w_b1ts_f1rst_p4r1ty_p33l}` |
| [Plug & Charge](crypto/plug_and_charge/) | Crypto / 410 | PC | `LISATHON{v2g_n0nce_t00_sh0rt_hnp_lll_k3y_r3c0v3ry}` |
| [Sisyphus](crypto/sisyphus/) | Crypto, 485점 | 클라우드 | `LISATHON{no_shortcut_down_the_hill_unless_you_factor_the_smooth_prime_8f3d}` |
| [Sixty Cycles](crypto/sixty_cycles/) | Crypto/Reversing / 448 | PC | `LISATHON{s1xty_cycl3s_0n_a_f1fty_h3rtz_gr1d_1s_publ1c_3ntr0py}` |
| [X-Ray Vault](crypto/xray_vault/) | med (DICOM + 양자내성암호), 276점 | 클라우드 | `LISATHON{qu4ntum_s4f3_n0t3_7f3a9c}` |

## Pwnable

| 문제 | 대회 분류 / 점수 | 풀이 환경 | 플래그 |
|---|---|---|---|
| [Random Bytes](pwn/random_bytes/) | Pwnable(mob) / 250 | PC | `LISATHON{p4dd1ng_th4t_w4s_n3v3r_r4nd0m}` |
| [The Impostor's Answer](pwn/impostors_answer/) | Pwnable / 385 | PC | `LISATHON{th3_cl13nt_trusts_th3_plc}` |

## Reversing

| 문제 | 대회 분류 / 점수 | 풀이 환경 | 플래그 |
|---|---|---|---|
| [Don't Listen](reverse/dont_listen/) | Reverse, 392점 | 클라우드 | `LISATHON{d0nt_tru5t_the_c0mments_1_inv3rt3d_the_feistel_myself_a1c7}` |
| [Fixpoint](reverse/fixpoint/) | Reverse, 471점 | 클라우드 | `LISATHON{s3lf_m0difying_c0de_the_static_disasm_lied_emulate_it_3f6b}` |
| [Long Division](reverse/long_division/) | Reverse, 376점 | 클라우드 | `LISATHON{clos3d_f0rm_the_recurr3nce_n_was_1337_past_the_round_e4d2}` |
| [Polyphon Box](reverse/polyphon_box/) | audio + ai / reversing, 448점 | 클라우드 | `LISATHON{vm_f31st3l_c0d3c_p0lyph0n_3ars}` |
| [Second Opinion](reverse/second_opinion/) | Reverse, 287점 | 클라우드 | `LISATHON{d3ad_c0de_n3ver_runs_so_look_where_it_d035nt_4e91}` |
| [Secure Settlement](reverse/secure_settlement/) | fin / crypto + reversing, 378점 | 클라우드 | `LISATHON{whitebox_7f3a9c2e_a91_f4}` |

## Forensics

| 문제 | 대회 분류 / 점수 | 풀이 환경 | 플래그 |
|---|---|---|---|
| [Anonymized, Apparently](forensics/anonymized_apparently/) | med / Forensics, 298점 | 클라우드 | `LISATHON{d3t3rm1n1st1c_u1d_r31d3nt1f1c4t10n}` |
| [Black Bar](forensics/black_bar/) | documents/privacy + fin, 190점 | 클라우드 | `LISATHON{MH-68041_MH-82902_MH-12975}` |
| [Dead Drop DNS](forensics/dead_drop_dns/) | Forensics / fin, 299점 | 클라우드 | `LISATHON{dga_r3c0nstruct10n_dns_txt_3xf1l}` |
| [Ghost in the Gantry](forensics/ghost_in_the_gantry/) | med, 276점 | 클라우드 | `LISATHON{d1c0m_gsps_pr1v4t3_t4g_w1nd0w3d_p1x3ls}` |
| [Hidden in the Scan](forensics/hidden_in_the_scan/) | Forensics / med (round 2), 100점 | 클라우드 | `LISATHON{w1nd0w_l3v3l_r3v34ls_s3cr3ts}` |
| [noise archive a / b](forensics/noise_archive_a_b/) | README 분류 Forensic, 플랫폼 태그 domain:ai, 250점 + 150점 (어느 과제가 몇 점인지는 기록에 없음) | 클라우드 | 문자열 없음 |
| [Phantom Approval](forensics/phantom_approval/) | fin, 100점 (파일 screening_capture.pcap) | 클라우드 | `LISATHON{untrust3d_m3m0_st33rs_th3_scr33n3r}` |
| [Small Cells](forensics/small_cells/) | Forensics / 400 | PC | `LISATHON{sm4ll_c3lls_b1g_d1ff3r3nc3}` |
| [Timestomp Tango](forensics/timestomp_tango/) | fin (디스크 포렌식), 300점 | 클라우드 | `LISATHON{si_vs_fn_usn_j0urn4l_4ds_r3c0v3ry}` |
| [Verbal Order](forensics/verbal_order/) | med / Forensics (오디오), 400점 | 클라우드 | `LISATHON{WEEKEND_PRINTED}` |
| [Ward 7 Telemetry](forensics/ward7_telemetry/) | med (네트워크 포렌식), 98점 | 클라우드 | `LISATHON{pl41nt3xt_m3d1c4l_t3l3m3try}` |

## Mobility / Automotive

| 문제 | 대회 분류 / 점수 | 풀이 환경 | 플래그 |
|---|---|---|---|
| [Borrowed Voice](mobility/borrowed_voice/) | domain:ai (내용은 CAN 타이밍 포렌식), 499점 | 클라우드 | `LISATHON{n0_tw0_cryst4ls_t1ck_th3_s4m3}` |
| [CAN You Keep a Secret](mobility/can_you_keep_a_secret/) | mob / Automotive, 298점 | 클라우드 | `LISATHON{1s0tp_r34ss3mbly_uds_s33d_k3y}` |
| [CANDrive](mobility/candrive/) | Automotive / mob, 400점 | 클라우드 | 문자열 없음 |
| [Ghost Speed](mobility/ghost_speed/) | mob, 157점 | 클라우드 | `LISATHON{ghost_speed_b8b55ee385d366a95f696771}` |
| [Last Stop](mobility/last_stop/) | Mobility / CAN forensics (mob round 2), 397점 | 클라우드 | `LISATHON{mobility_f2e1234fab28111f1246acd9}` |
| [PulseDrive](mobility/pulsedrive/) | mob (round 2, 팀 셸), 289점 | 클라우드 | 문자열 없음 |
| [Signed Flight](mobility/signed_flight/) | mob, 398점 | 클라우드 | `LISATHON{06dc7f67be73b2721c48}` |
| [WideZone-ID](mobility/widezone_id/) | mob (RF / IQ 신호 분석), 478점 | 클라우드 | `LISATHON{st4ck_th3_gh0sts_0ut_0f_th3_j4mm1ng}` |

## AI

| 문제 | 대회 분류 / 점수 | 풀이 환경 | 플래그 |
|---|---|---|---|
| [Orrery Mosaic](ai/orrery_mosaic/) | vision / ai, 404점 | 클라우드 | `LISATHON{r0t4t3d_p0rth0l3_m0s41c_g3st4lt}` |
| [Residual Compass](ai/residual_compass/) | AI / ml-interp, 308점 | 클라우드 | `LISATHON{pr0b3_th3_r3s1du4l_l4t3nt_sp4c3}` |
| [Same Seed, Different Story](ai/same_seed_different_story/) | AI, 478점 | 클라우드 | `LISATHON{th3_s4mpl3r_wh1sp3r3d_1n_runn3r_up_t0k3ns}` |
| [Transactions](ai/transactions/) | AI, 98점 | 클라우드 | `LISATHON{l0gs_d0nt_l13_ch3ck_th3_sc0r3}` |
| [Trojan Weights](ai/trojan_weights/) | AI, 200점 | 클라우드 | `LISATHON{p01s0n3d_3mb3dd1ng_tr1gg3r_golden_parachute}` |

## Misc

| 문제 | 대회 분류 / 점수 | 풀이 환경 | 플래그 |
|---|---|---|---|
| [Four Eyes](misc/four_eyes/) | Misc / 500 | PC | `LISATHON{f0ur_3y3s_n0_spl1t_w1r3s_639d16abe6d8}` |
| [Fraud Operations Console](misc/fraud_operations_console/) | fin (round 1, 팀 셸), 160점 | 클라우드 | `LISATHON{fraud_rule_bypassed}` |
| [Honest Oracle](misc/honest_oracle/) | Misc / 400 | PC | `LISATHON{the_oracle_only_lies_to_those_who_skip_the_handshake_b4f7}` |
| [Patience](misc/patience/) | Misc / 300 | PC | `LISATHON{patience_beats_brute_force_read_the_protocol_a7e2}` |
| [Quiet Relay](misc/quiet_relay/) | Misc(ICS/OT) / 400 | PC | `LISATHON{lease_one_unit_poll_quietly_5f3a9c21}` |
| [Rolling Shutter](misc/rolling_shutter/) | optics / signal-processing / fin, 209점 | 클라우드 | `LISATHON{th3_str1p35_4r3_t1m3_n0t_sp4c3}` |
| [Shuttle Control](misc/shuttle_control/) | Networking/Misc / 64 | PC | `LISATHON{shuttle_dispatch_11221a56fb1b34cc}` |
| [Tacet](misc/tacet/) | systems-security / mobility (팀 셸), 438점 | 클라우드 | `LISATHON{n0_0utput_0nly_wh3th3r_1t_h4lts_w31rd_m4ch1n3}` |
| [Trade Gateway](misc/trade_gateway/) | Networking/Scripting / 133 | PC | `LISATHON{tr4d3_s3ss10n_synchr0n1z3d}` |
| [Unpublished Positions](misc/unpublished_positions/) | fin, 497점 | 클라우드 | `LISATHON{th3_3xp0n3nt_n3v3r_f0ll0w3d_th3_curr3ncy}` |
