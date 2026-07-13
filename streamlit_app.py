# app.py
# Streamlit (stlite) 학습용 물리 시뮬레이터
# 포함: 중력 / 등가속도-등속 / 관성과 질량(신호등+손) / 운동량·충격량
# 주석: 한글 설명 포함. 외부 이미지 불필요. matplotlib 사용.

import streamlit as st
import numpy as np
import matplotlib.pyplot as plt
import time
from math import sin, cos, radians, sqrt

st.set_page_config(layout="wide", page_title="역학 실험실 시뮬레이터")

# -------------------------
# 유틸: 안전 숫자 변환 및 클램프
# -------------------------
def safe_float(x, fallback=0.0):
    try:
        v = float(x)
        if not np.isfinite(v):
            return fallback
        return v
    except:
        return fallback

def clamp(v, lo, hi):
    return max(lo, min(hi, v))

# -------------------------
# 세션 상태 초기화
# -------------------------
if "sim" not in st.session_state:
    st.session_state.sim = "중력 시뮬레이션"
if "running" not in st.session_state:
    st.session_state.running = False
if "pause" not in st.session_state:
    st.session_state.pause = False

# 각 시뮬레이션별 시간 상태
if "t_grav" not in st.session_state: st.session_state.t_grav = 0.0
if "t_motion" not in st.session_state: st.session_state.t_motion = 0.0
if "t_inertia" not in st.session_state: st.session_state.t_inertia = 0.0

# -------------------------
# 레이아웃: 사이드바 컨트롤
# -------------------------
st.sidebar.title("시뮬레이션 선택 및 공통 제어")
sim_choice = st.sidebar.selectbox("시뮬레이션", 
                                  ["중력 시뮬레이션", "등가속도 / 등속 운동", "관성과 질량", "운동량과 충격량"],
                                  index=["중력 시뮬레이션","등가속도 / 등속 운동","관성과 질량","운동량과 충격량"].index(st.session_state.sim))
st.session_state.sim = sim_choice

col_control = st.sidebar.container()
with col_control:
    start_btn = st.button("시작 (Start)")
    pause_btn = st.button("일시정지 (Pause)")
    reset_btn = st.button("리셋 (Reset)")

# 단축키 안내
st.sidebar.markdown("**단축키**: S 시작 · P 일시정지 · R 리셋 (브라우저 포커스 필요)")

# 키 입력은 Streamlit에서 직접 처리 불가하므로 버튼 사용 권장

# -------------------------
# 공통 버튼 동작
# -------------------------
def do_start():
    st.session_state.running = True
    st.session_state.pause = False

def do_pause():
    st.session_state.pause = True
    st.session_state.running = False

def do_reset():
    st.session_state.running = False
    st.session_state.pause = False
    st.session_state.t_grav = 0.0
    st.session_state.t_motion = 0.0
    st.session_state.t_inertia = 0.0

if start_btn:
    do_start()
if pause_btn:
    do_pause()
if reset_btn:
    do_reset()

# -------------------------
# 페이지별 UI 및 로직
# -------------------------
st.title("학습용 역학 실험실 시뮬레이터")
st.markdown("다음 탭에서 시뮬레이션을 선택하고 **시작/일시정지/리셋** 버튼으로 제어하세요.")

# 레이아웃: 두 열 (시각화 / 컨트롤+그래프)
left_col, right_col = st.columns([2, 1])

# ---------- 중력 시뮬레이션 ----------
if st.session_state.sim == "중력 시뮬레이션":
    with right_col:
        st.header("설정")
        mass1 = st.slider("질량 A (kg)", 0.1, 100.0, 10.0, step=0.1, key="g_mass1")
        mass2 = st.slider("질량 B (kg)", 0.1, 100.0, 50.0, step=0.1, key="g_mass2")
        planet = st.selectbox("행성", ["지구 (g=9.8)", "달 (g=1.62)"])
        g_val = 9.8 if "지구" in planet else 1.62
        max_time = st.slider("시뮬레이션 최대시간 (s)", 1.0, 12.0, 6.0, step=0.5)
        st.markdown("**진공 상태**: 공기 저항 없음")

    with left_col:
        st.header("중력 시뮬레이션 (자유낙하)")
        canvas = st.empty()

        # 애니메이션 루프 (간단한 프레임 업데이트)
        dt = 0.05  # 초 단위 프레임
        # 시작/일시정지/리셋 상태 반영
        if st.session_state.running:
            st.session_state.t_grav += dt
            if st.session_state.t_grav > max_time:
                st.session_state.t_grav = max_time
                st.session_state.running = False

        t = st.session_state.t_grav
        # 물리 계산
        def y_pos(s, canvas_h, margin=40):
            # s: 물리적 거리 (m), map to pixel
            # max physical distance
            max_s = 0.5 * g_val * max_time * max_time
            if not np.isfinite(max_s) or max_s <= 0:
                max_s = 1.0
            y = margin + (s / max_s) * (canvas_h - 2*margin)
            return clamp(y, margin, canvas_h - margin)

        s1 = 0.5 * g_val * t * t
        s2 = 0.5 * g_val * t * t  # 질량 무관
        v1 = g_val * t
        v2 = g_val * t

        # 그리기: matplotlib 캔버스
        fig, ax = plt.subplots(figsize=(8,6))
        ax.set_facecolor("#f7fbff")
        ax.set_xlim(0, 10)
        ax.set_ylim(0, 10)
        ax.axis('off')

        # 배경: 바닥선
        ax.hlines(1, 0.5, 9.5, colors="#444", linewidth=2)

        # 물체 위치 매핑 (픽셀 좌표 대신 축 좌표 사용)
        # 위에서 아래로 떨어지는 느낌: y축은 위->아래로 증가시키기 위해 invert
        canvas_h = 8.0
        y_pix1 = y_pos(s1, canvas_h)
        y_pix2 = y_pos(s2, canvas_h)

        # 두 물체 그리기 (색상 다르게)
        ax.scatter(2, canvas_h - y_pix1 + 1, s=600, c='red', edgecolors='k', label=f'A: {mass1}kg')
        ax.scatter(4, canvas_h - y_pix2 + 1, s=900, c='blue', edgecolors='k', label=f'B: {mass2}kg')

        # 힘 벡터 (시각적 크기: weight)
        w1 = mass1 * g_val
        w2 = mass2 * g_val
        # normalize arrow length for display
        max_w = max(1.0, mass2 * g_val)
        arrow1 = 0.6 * (w1 / max_w)
        arrow2 = 0.6 * (w2 / max_w)
        ax.annotate('', xy=(2.5, canvas_h - y_pix1 + 0.5), xytext=(2.5, canvas_h - y_pix1 + 0.5 + arrow1),
                    arrowprops=dict(facecolor='orange', alpha=0.7, width=6, headwidth=12))
        ax.annotate('', xy=(4.5, canvas_h - y_pix2 + 0.5), xytext=(4.5, canvas_h - y_pix2 + 0.5 + arrow2),
                    arrowprops=dict(facecolor='orange', alpha=0.7, width=6, headwidth=12))

        # 레이블 및 설명
        ax.text(6.0, 8.6, f"시간 t = {t:.2f} s", fontsize=12)
        ax.text(6.0, 8.2, f"속도 v = {v1:.2f} m/s (둘 다 동일)", fontsize=11, color='black')
        ax.legend(loc='upper right')

        # 오른쪽에 속도-시간 그래프을 작게 추가
        ax2 = fig.add_axes([0.62, 0.12, 0.32, 0.28])
        times = np.linspace(0, max_time, 200)
        velocities = g_val * times
        ax2.plot(times, velocities, color='#2ecc71')
        ax2.scatter([t], [v1], color='red', s=40)  # 빨간 점: 물체 A
        ax2.scatter([t], [v2], color='blue', s=40)  # 파란 점: 물체 B
        # 눈금: 시간 1초 단위, 속도 10 m/s 단위
        ax2.set_xticks(np.arange(0, max_time+1, 1.0))
        maxV = g_val * max_time
        stepV = max(1, int(np.ceil(maxV / 6.0 / 1.0)) * 10) if maxV>10 else 10
        # 안전한 y ticks
        y_ticks = np.arange(0, maxV + stepV, stepV)
        if len(y_ticks) == 0:
            y_ticks = np.arange(0, maxV + 1, 1)
        ax2.set_yticks(y_ticks)
        ax2.set_xlabel("시간 (s)")
        ax2.set_ylabel("속도 (m/s)")
        ax2.grid(alpha=0.2)

        canvas.pyplot(fig, clear_figure=True)

        # 설명 텍스트
        st.markdown("**해설**: 진공 상태에서는 질량과 관계없이 동일한 가속도 g를 받아 같은 시간에 떨어집니다. 그래프의 빨간/파란 점은 각각 물체 A/B의 현재 속도를 나타냅니다.")

# ---------- 등가속도 / 등속 운동 ----------
elif st.session_state.sim == "등가속도 / 등속 운동":
    with right_col:
        st.header("설정")
        g_motion = st.slider("g (m/s²)", 1.0, 20.0, 9.8, step=0.1)
        v0 = st.slider("초기 속도 v0 (m/s)", 0.0, 80.0, 20.0, step=1.0)
        angle = st.slider("발사 각도 (deg)", 5, 80, 30, step=1)
        max_time = st.slider("시뮬레이션 최대시간 (s)", 1.0, 12.0, 6.0, step=0.5)

    with left_col:
        st.header("수직 낙하 vs 수평 투사체 (포물선)")
        canvas = st.empty()

        dt = 0.05
        if st.session_state.running:
            st.session_state.t_motion += dt
            if st.session_state.t_motion > max_time:
                st.session_state.t_motion = max_time
                st.session_state.running = False

        t = st.session_state.t_motion
        # 수직 낙하 (왼쪽)
        s_vert = 0.5 * g_motion * t * t
        v_vert = g_motion * t

        # 수평 투사체 (오른쪽)
        rad = radians(angle)
        v0x = v0 * cos(rad)
        v0y = v0 * sin(rad)
        x_proj = v0x * t
        y_proj = v0y * t - 0.5 * g_motion * t * t  # 물리적 y (m)

        # 그래프: 3분할 (a-t, v-t, s-t) 및 각 그래프별 색 점
        fig = plt.figure(figsize=(10,6))
        gs = fig.add_gridspec(3, 2, width_ratios=[1,1], height_ratios=[1,1,1], hspace=0.4, wspace=0.3)

        # 왼쪽 상단: 애니메이션 캔버스 (간단)
        ax_anim = fig.add_subplot(gs[:,0])
        ax_anim.set_title("애니메이션: 왼쪽=수직 낙하(파랑), 오른쪽=수평투사(주황)")
        ax_anim.set_xlim(0, 12)
        ax_anim.set_ylim(-2, 8)
        ax_anim.axis('off')
        # draw vertical drop
        ax_anim.scatter(2, 6 - (s_vert / (0.5*g_motion*max_time*max_time))*6, s=300, c='blue', label='등가속도')
        # draw projectile trajectory curve
        times = np.linspace(0, max_time, 200)
        traj_x = v0x * times
        traj_y = v0y * times - 0.5 * g_motion * times**2
        # map to display coords
        # normalize x to [4,11], y to [0,6]
        ax_anim.plot(4 + (traj_x / max(1, max(traj_x))) * 7, 6 - (traj_y - min(traj_y)) / (max(traj_y)-min(traj_y)+1e-6) * 6, color='#ff8c42', alpha=0.7)
        # current projectile pos
        if np.isfinite(x_proj) and np.isfinite(y_proj):
            px = 4 + (x_proj / max(1, max(traj_x))) * 7
            py = 6 - (y_proj - min(traj_y)) / (max(traj_y)-min(traj_y)+1e-6) * 6
            ax_anim.scatter(px, py, s=120, c='#ff8c42', edgecolors='k')

        ax_anim.legend(loc='upper right')

        # 오른쪽 상단: a-t (가속도-시간)
        ax_at = fig.add_subplot(gs[0,1])
        ax_at.set_title("가속도 - 시간 (a-t)")
        times_plot = np.linspace(0, max_time, 200)
        ax_at.plot(times_plot, [g_motion]*len(times_plot), color='blue', label='등가속도 a=g')
        # projectile vertical component magnitude (abs)
        ax_at.plot(times_plot, [abs(-g_motion)]*len(times_plot), color='orange', linestyle='--', label='투사체 수직 성분(절대값)')
        ax_at.scatter([t],[g_motion], color='blue')
        ax_at.scatter([t],[abs(-g_motion)], color='orange')
        ax_at.set_xlabel("시간 (s)")
        ax_at.set_ylabel("가속도 (m/s²)")
        ax_at.grid(alpha=0.2)
        ax_at.legend(fontsize=8)

        # 중간 오른쪽: v-t (속도-시간)
        ax_vt = fig.add_subplot(gs[1,1])
        ax_vt.set_title("속도 - 시간 (v-t)")
        # left: v = g*t
        ax_vt.plot(times_plot, g_motion * times_plot, color='blue', label='등가속도 물체 속도')
        # right: projectile speed magnitude
        speeds = [sqrt((v0*cos(rad))**2 + (v0*sin(rad) - g_motion*tt)**2) for tt in times_plot]
        ax_vt.plot(times_plot, speeds, color='#ff8c42', label='투사체 속도(크기)')
        # current points
        ax_vt.scatter([t],[g_motion*t], color='blue')
        ax_vt.scatter([t],[sqrt((v0*cos(rad))**2 + (v0*sin(rad) - g_motion*t)**2)], color='#ff8c42')
        ax_vt.set_xlabel("시간 (s)")
        ax_vt.set_ylabel("속도 (m/s)")
        ax_vt.grid(alpha=0.2)
        ax_vt.legend(fontsize=8)

        # 하단 오른쪽: s-t (거리-시간)
        ax_st = fig.add_subplot(gs[2,1])
        ax_st.set_title("거리 - 시간 (s-t)")
        # left: vertical distance
        ax_st.plot(times_plot, 0.5 * g_motion * times_plot**2, color='blue', label='수직 거리')
        # right: horizontal distance of projectile
        ax_st.plot(times_plot, v0x * times_plot, color='#6ab04c', label='수평 거리(투사체)')
        ax_st.scatter([t],[0.5 * g_motion * t**2], color='blue')
        ax_st.scatter([t],[v0x * t], color='#6ab04c')
        ax_st.set_xlabel("시간 (s)")
        ax_st.set_ylabel("거리 (m)")
        ax_st.grid(alpha=0.2)
        ax_st.legend(fontsize=8)

        st.pyplot(fig, clear_figure=True)

        st.markdown("**해설**: 각 그래프마다 현재 시점을 **각 색의 점**으로 표시했습니다. 파란 점은 등가속도 물체, 주황 점은 투사체의 속도/궤적을 나타냅니다. 투사체는 왼쪽 위에서 출발해 오른쪽 아래로 떨어지는 포물선 궤적을 그립니다.")

# ---------- 관성과 질량 (신호등 + 손 오브젝트) ----------
elif st.session_state.sim == "관성과 질량":
    with right_col:
        st.header("설정")
        force = st.slider("가해지는 힘 F (N)", 0.1, 100.0, 10.0, step=0.1)
        mass_ball = st.slider("볼링공 질량 (kg)", 1.0, 12.0, 6.0, step=0.1)
        mass_ping = st.slider("탁구공 질량 (kg)", 0.0, 2.0, 0.05, step=0.01)
        st.markdown("**신호등**: 초록 불이 켜질 때 손이 나타나 물체를 밀어냅니다.")

    with left_col:
        st.header("관성과 질량: 신호등 → 손 → 출발")
        canvas = st.empty()

        # 신호등 상태: 0=빨강,1=노랑,2=초록,3=완료(주행중)
        if "traffic" not in st.session_state:
            st.session_state.traffic = 0
            st.session_state.traffic_time = 0.0
            st.session_state.hand_progress = 0.0
            st.session_state.vel_ball = 0.0
            st.session_state.vel_ping = 0.0
            st.session_state.pos_ball = 0.0
            st.session_state.pos_ping = 0.0
            st.session_state.stopwatch_ball = 0.0
            st.session_state.stopwatch_ping = 0.0

        # 신호등 타이머 진행 (자동)
        # 신호등은 Start 버튼을 눌러서 시작되도록: running flag triggers traffic sequence
        if st.session_state.running and st.session_state.traffic == 0:
            # 시작 신호등 시퀀스: 1초 빨강, 1초 노랑, 1초 초록 -> then push
            st.session_state.traffic = 1
            st.session_state.traffic_time = 0.0

        # tick progression (간단한 프레임 진행)
        tick_dt = 0.1
        if st.session_state.running and st.session_state.traffic > 0 and st.session_state.traffic < 4:
            st.session_state.traffic_time += tick_dt
            # 빨강(1) 1.0s -> 노랑(2) 1.0s -> 초록(3) 1.0s -> 주행(4)
            if st.session_state.traffic == 1 and st.session_state.traffic_time >= 1.0:
                st.session_state.traffic = 2
                st.session_state.traffic_time = 0.0
            elif st.session_state.traffic == 2 and st.session_state.traffic_time >= 1.0:
                st.session_state.traffic = 3
                st.session_state.traffic_time = 0.0
            elif st.session_state.traffic == 3 and st.session_state.traffic_time >= 0.5:
                # 초록 불이 켜지면 손이 밀고 물체가 가속 시작
                st.session_state.traffic = 4
                st.session_state.traffic_time = 0.0
                # initialize velocities and stopwatches
                st.session_state.vel_ball = 0.0
                st.session_state.vel_ping = 0.0
                st.session_state.pos_ball = 0.0
                st.session_state.pos_ping = 0.0
                st.session_state.stopwatch_ball = time.time()
                st.session_state.stopwatch_ping = time.time()

        # 주행 중 물리 업데이트
        if st.session_state.traffic == 4 and st.session_state.running:
            # dt small step
            dts = 0.05
            a_ball = force / max(1e-6, mass_ball)
            a_ping = force / max(1e-6, mass_ping)
            st.session_state.vel_ball += a_ball * dts
            st.session_state.vel_ping += a_ping * dts
            st.session_state.pos_ball += st.session_state.vel_ball * dts
            st.session_state.pos_ping += st.session_state.vel_ping * dts

        # 그리기: 신호등, 손, 물체
        fig, ax = plt.subplots(figsize=(8,5))
        ax.set_xlim(0, 10)
        ax.set_ylim(0, 6)
        ax.axis('off')
        # 신호등 그리기 (좌측 상단)
        ax.add_patch(plt.Circle((1.0,5.0), 0.3, color='lightgray'))
        ax.add_patch(plt.Circle((1.0,4.5), 0.3, color='lightgray'))
        ax.add_patch(plt.Circle((1.0,4.0), 0.3, color='lightgray'))
        # color by state
        if st.session_state.traffic == 1:
            ax.add_patch(plt.Circle((1.0,5.0), 0.3, color='red'))
        elif st.session_state.traffic == 2:
            ax.add_patch(plt.Circle((1.0,4.5), 0.3, color='yellow'))
        elif st.session_state.traffic >= 3:
            ax.add_patch(plt.Circle((1.0,4.0), 0.3, color='green'))

        # 손 오브젝트: 초록 불에서 잠깐 나타나 밀어내는 애니메이션
        if st.session_state.traffic in (3,4):
            # hand position moves from left to right slightly
            hand_x = 1.6 + min(1.0, st.session_state.traffic_time * 2.0)
            ax.add_patch(plt.Rectangle((hand_x, 3.2), 0.6, 0.6, color='#f1c40f', alpha=0.9))
            ax.text(hand_x+0.1, 3.05, "손", fontsize=9)

        # 물체: 볼링공(갈색)과 탁구공(녹색)
        ax.add_patch(plt.Circle((4 + st.session_state.pos_ball*0.02, 3.8), 0.4, color='#8b5a2b'))
        ax.text(4 + st.session_state.pos_ball*0.02 - 0.2, 3.4, f"볼링공 m={mass_ball:.1f}kg", fontsize=9)
        ax.add_patch(plt.Circle((4 + st.session_state.pos_ping*0.02, 2.6), 0.18, color='#2ecc71'))
        ax.text(4 + st.session_state.pos_ping*0.02 - 0.2, 2.3, f"탁구공 m={mass_ping:.2f}kg", fontsize=9)

        # 힘 벡터 표시 (간단)
        ax.arrow(3.5, 3.8, 0.6, 0, head_width=0.08, head_length=0.08, color='orange', alpha=0.7)
        ax.arrow(3.5, 2.6, 0.6, 0, head_width=0.05, head_length=0.05, color='orange', alpha=0.7)

        # 초시계 표시
        if st.session_state.traffic >= 4:
            elapsed_ball = time.time() - st.session_state.stopwatch_ball
            elapsed_ping = time.time() - st.session_state.stopwatch_ping
        else:
            elapsed_ball = elapsed_ping = 0.0
        ax.text(6.0, 5.2, f"볼링공 시간: {elapsed_ball:.2f} s", fontsize=10)
        ax.text(6.0, 4.8, f"탁구공 시간: {elapsed_ping:.2f} s", fontsize=10)

        st.pyplot(fig, clear_figure=True)
        st.markdown("**해설**: 신호등이 초록일 때 손이 물체를 밀어내며, 같은 힘을 가했을 때 질량이 큰 물체의 가속도가 더 작아 움직임이 느립니다.")

# ---------- 운동량과 충격량 ----------
elif st.session_state.sim == "운동량과 충격량":
    with right_col:
        st.header("입력")
        mass_m = st.number_input("질량 m (kg)", min_value=0.01, max_value=80.0, value=2.0, step=0.01)
        v0 = st.number_input("초기속도 v0 (m/s)", value=5.0, step=0.1)
        v1 = st.number_input("충돌 후속도 v1 (m/s)", value=0.0, step=0.1)
        dt_imp = st.number_input("충격 시간 Δt (s)", min_value=0.0001, max_value=80.0, value=0.2, step=0.001)
        if st.button("계산"):
            # 계산
            delta_v = v1 - v0
            F = mass_m * (delta_v / dt_imp)
            impulse = F * dt_imp
            delta_p = mass_m * v1 - mass_m * v0
            st.success("계산 완료")
            st.write(f"Δv = {delta_v:.4f} m/s")
            st.write(f"F = m·(Δv/Δt) = {F:.4f} N")
            st.write(f"t·F = {impulse:.4f} N·s")
            st.write(f"Δp = {delta_p:.4f} kg·m/s")
            st.info("t·F 와 Δp 값이 같아야 합니다 (수치 오차 허용).")

    with left_col:
        st.header("시각화: 충돌 전후 위치 (정적)")
        fig, ax = plt.subplots(figsize=(8,4))
        ax.set_xlim(0, 10)
        ax.set_ylim(0, 4)
        ax.axis('off')
        # pre-collision (left) and post-collision (right)
        ax.scatter(2 + (v0 + 10) * 0.2, 2, s=300, c='#2b7cff', label='충돌 전 (v0)')
        ax.scatter(6 + (v1 + 10) * 0.2, 2, s=300, c='#ff6b6b', label='충돌 후 (v1)')
        ax.text(1, 0.5, "파란: 충돌 전  빨강: 충돌 후", fontsize=10)
        st.pyplot(fig, clear_figure=True)

# -------------------------
# 하단: 상태 표시 및 도움말
# -------------------------
st.markdown("---")
st.markdown("**상태**")
st.write(f"현재 시뮬레이션: **{st.session_state.sim}**")
st.write(f"실행 상태: **{'실행중' if st.session_state.running else '정지'}**")
st.write("문제가 있거나 더 정교한 상호작용(슬라이더 DOM 통합, 그래프 클릭 이동 등)을 원하면 알려주세요.")
