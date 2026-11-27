#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Mo phong quy dao do xe theo cong thuc trong 'So lieu test.pdf'.

Thuat toan hinh hoc: cung tron 1 (re phai) -> cung tron 2 (re trai)
-> di thang Pd de dat khoang cach M = N + Pd.

DON VI: cac kich thuoc Wc, Lc, R, Ds, Pd dung cung mot don vi
(vi du cm). Toc do su dung don vi kich thuoc/giay.

Chay:
    pip install numpy matplotlib pillow
    python mo_phong_do_xe_hai_cung_tron.py
    python mo_phong_do_xe_hai_cung_tron.py --save-gif mo_phong.gif --no-show
    python mo_phong_do_xe_hai_cung_tron.py --speed 14 --save-png quy_dao.png --no-show
"""
import argparse
from dataclasses import dataclass
import math
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter
from matplotlib.patches import Polygon, Rectangle
from matplotlib.widgets import Button, Slider


@dataclass(frozen=True)
class Parameters:
    Wc: float = 9.0            # chieu rong xe
    Lc: float = 20.0           # chieu dai xe
    R: float = 48.0            # ban kinh quay (theo quỹ đạo tâm xe)
    Ds: float = 9.0            # khoang cach theo tai lieu
    Pd: float = 2.0            # doan bu them: M - N = 2 (suy ra tu PDF)
    speed: float = 12.0        # don vi/giay
    fps: int = 30


def calculate_geometry(p: Parameters):
    if min(p.Wc, p.Lc, p.R, p.speed) <= 0 or p.Ds < 0 or p.Pd < 0:
        raise ValueError('Kich thuoc, ban kinh va toc do phai hop le.')
    d = p.Ds + p.Wc / 2
    ratio = (2 * p.R - p.Wc / 2 - d) / (2 * p.R)
    if not -1 <= ratio <= 1:
        raise ValueError('Khong the tim goc alpha voi cac tham so da chon.')
    alpha = math.asin(ratio)
    beta = math.pi / 2 - alpha
    if beta < 0:
        raise ValueError('Can chon tham so sao cho beta >= 0.')

    pf_ratio = (p.R - 2 * p.Wc / 3) / (p.R + 2 * p.Wc / 3)
    if not -1 <= pf_ratio <= 1:
        raise ValueError('Khong tinh duoc Pf(min).')
    pf_min = (p.R + 2 * p.Wc / 3) * math.cos(math.asin(pf_ratio))
    N = 2 * p.R * math.cos(alpha)
    M = N + p.Pd
    E = p.R * beta
    F = p.R * beta
    H = 2 * p.R * (1 - math.cos(beta))
    return dict(D=d, alpha=alpha, beta=beta, Pf_min=pf_min,
                N=N, M=M, E=E, F=F, H=H,
                total=E+F+p.Pd, Ds1_min=p.Ds+p.Wc)


def pose_at_distance(s: float, p: Parameters, g: dict):
    """Vi tri (x,y) va goc huong (rad) cua TAM xe.

    Bat dau (0,H), huong +Ox. Hai cung ket noi lien tuc, khong gay
    nhay goc huong. Chuyen dong la chay xuoi theo quỹ đạo hinh hoc.
    Day la goc tiep tuyen quy dao; khi lui, dau xe huong nguoc lai.
    """
    R, b, E, F, H = p.R, g['beta'], g['E'], g['F'], g['H']
    s = float(np.clip(s, 0, g['total']))
    if s <= E:
        phi = s / R
        return R*math.sin(phi), H-R*(1-math.cos(phi)), -phi
    if s <= E+F:
        phi = (s-E)/R
        x1 = R*math.sin(b)
        y1 = H-R*(1-math.cos(b))
        # doi tu cung quay phai sang cung quay trai
        x = x1 + R*(math.sin(phi-b)+math.sin(b))
        y = y1 + R*(math.cos(b)-math.cos(phi-b))
        return x, y, -b+phi
    return g['N'] + (s-E-F), 0.0, 0.0


def car_corners(x: float, y: float, theta: float, p: Parameters):
    local = np.array([[p.Lc/2,p.Wc/2], [p.Lc/2,-p.Wc/2],
                      [-p.Lc/2,-p.Wc/2], [-p.Lc/2,p.Wc/2]])
    c, s = math.cos(theta), math.sin(theta)
    rot = np.array([[c, -s], [s, c]])
    return local @ rot.T + [x,y]


def reverse_pose_at_distance(s: float, p: Parameters, g: dict):
    """Pose than xe khi lui: van toc nguoc voi huong dau xe."""
    x, y, tangent = pose_at_distance(s, p, g)
    return x, y, tangent + math.pi


def setup_plot(p: Parameters, g: dict):
    fig, ax = plt.subplots(figsize=(14,7))
    fig.subplots_adjust(right=0.72)
    fig.suptitle('MO PHONG LUI XE VAO O DO - HAI CUNG TRON', fontsize=14, weight='bold')

    s_values = np.linspace(0,g['total'],850)
    positions = np.array([pose_at_distance(s,p,g)[:2] for s in s_values])
    first = positions[s_values <= g['E']]
    second = positions[(s_values >= g['E']) & (s_values <= g['E']+g['F'])]
    straight = positions[s_values >= g['E']+g['F']]

    ax.plot(first[:,0],first[:,1],color='tab:purple',lw=2.5,label='1. Lui: danh lai trai')
    ax.plot(second[:,0],second[:,1],color='tab:orange',lw=2.5,label='2. Lui: danh lai phai')
    ax.plot(straight[:,0],straight[:,1],color='tab:green',lw=2.5,label='Di thang Pd')

    ax.scatter([0,g['N'],g['M']],[g['H'],0,0],c=['black','tab:green','tab:red'],zorder=4)
    ax.text(0,g['H']+p.Wc,'S: Bat dau',ha='center')
    ax.text(g['M'],p.Wc+1,'C: Dich',ha='center')

    # Vung dich minh hoa o cuoi duong. KHONG dai dien cho mo hinh vat can
    # hay kiem tra va cham: PDF chi co hinh hoc quy dao.
    margin = p.Wc * 0.3
    dest = Rectangle((g['M']-p.Lc/2-margin,-p.Wc/2-margin),
                     p.Lc+2*margin,p.Wc+2*margin,
                     facecolor='#e2f4df',edgecolor='tab:green',ls='--',lw=2)
    ax.add_patch(dest)
    ax.text(g['M'], -p.Wc/2-margin-2, 'O DO XE', ha='center', color='darkgreen')
    ax.axhline(-p.Wc/2-margin-5, color='dimgray', lw=4, alpha=0.5)
    ax.annotate('',xy=(g['M'],g['H']-5),xytext=(0,g['H']-5),
                arrowprops=dict(arrowstyle='<->',color='gray'))
    ax.text(g['M']/2,g['H']-8,f'M = {g["M"]:.2f}',ha='center',color='dimgray')

    car = Polygon(car_corners(*pose_at_distance(0,p,g),p),
                  closed=True, facecolor='#399bd3',edgecolor='black',alpha=0.85,zorder=5)
    ax.add_patch(car)
    head_line, = ax.plot([],[],lw=2,color='navy',zorder=6)
    visited, = ax.plot([],[],lw=2,color='tab:blue',alpha=0.65)
    status = ax.text(1.02,0.44,'',va='top',transform=ax.transAxes,fontsize=9,
                     family='monospace')
    formula = (f'Wc = {p.Wc:g} | Lc = {p.Lc:g} | R = {p.R:g}\n'
               f'Ds = {p.Ds:g} | Ds1 >= {g["Ds1_min"]:.2f}\n'
               f'Pf(min) = {g["Pf_min"]:.2f}\n'
               f'D = {g["D"]:.2f}\n'
               f'alpha = {math.degrees(g["alpha"]):.2f} deg\n'
               f'beta  = {math.degrees(g["beta"]):.2f} deg\n'
               f'N = {g["N"]:.2f} | M = {g["M"]:.2f}\n'
               f'E = {g["E"]:.2f} | F = {g["F"]:.2f}\n'
               f'Pd = {p.Pd:.2f}\n'
               '-----------------------\n')
    ax.text(1.02,0.97,formula,transform=ax.transAxes,va='top',fontsize=9,
            family='monospace')
    ax.set_xlim(-p.Lc,g['M']+p.Lc)
    ax.set_ylim(-p.Lc, g['H']+p.Lc)
    ax.set_aspect('equal',adjustable='box')
    ax.set_xlabel('x (don vi chieu dai)')
    ax.set_ylabel('y (don vi chieu dai)')
    ax.grid(alpha=0.25)
    ax.legend(loc='lower left')
    return fig,ax,car,head_line,visited,status,s_values,positions


class ParkingSimulation:
    """Cap nhat hinh ve va dieu khien xem tung buoc cua qua trinh lui xe."""

    def __init__(self, p, g):
        self.p, self.g = p, g
        (self.fig, self.ax, self.car, self.head_line, self.visited,
         self.status, self.ss, self.xy) = setup_plot(p, g)
        self.frame_count = max(2, math.ceil(g['total']/p.speed*p.fps)+1)
        self.frame = 0
        self.paused = False
        self.animation = None
        self.slider = None
        self._syncing_slider = False
        self.cabin = Polygon(np.zeros((4, 2)), facecolor='#d6f1ff',
                             edgecolor='navy', zorder=7)
        self.ax.add_patch(self.cabin)
        self.front = self.ax.text(0, 0, 'DAU', ha='center', va='center', fontsize=8, zorder=9)
        self.rear = self.ax.text(0, 0, 'DUOI', ha='center', va='center', fontsize=8,
                                 color='darkred', zorder=9)
        self.motion = self.ax.annotate('', xy=(0, 0), xytext=(0, 0), zorder=8,
                                       arrowprops=dict(arrowstyle='->', color='crimson', lw=2))
        self.wheels = []
        for _ in range(4):
            wheel = Polygon(np.zeros((4, 2)), facecolor='#222222', zorder=8)
            self.ax.add_patch(wheel)
            self.wheels.append(wheel)
        self.update_frame(0)

    def update_frame(self, frame):
        self.frame = min(self.frame_count-1, max(0, int(frame)))
        p, g = self.p, self.g
        distance = min(g['total'], self.frame*p.speed/p.fps)
        x, y, heading = reverse_pose_at_distance(distance, p, g)
        forward = np.array([math.cos(heading), math.sin(heading)])
        left = np.array([-forward[1], forward[0]])
        center = np.array([x, y])
        self.car.set_xy(car_corners(x, y, heading, p))
        self.head_line.set_data([x, x+forward[0]*p.Lc*0.6],
                                [y, y+forward[1]*p.Lc*0.6])
        cabin_center = center + forward*p.Lc*0.08
        self.cabin.set_xy(car_corners(*cabin_center, heading,
                                      Parameters(Lc=p.Lc*0.35, Wc=p.Wc*0.7)))
        self.front.set_position(center+forward*p.Lc*0.36)
        self.rear.set_position(center-forward*p.Lc*0.35)
        self.motion.xy = center-forward*p.Lc*0.85
        self.motion.set_position(center-forward*p.Lc*0.52)
        finished = distance >= g['total']
        if finished:
            phase, steering = 'DA DO XE XONG', 0.0
        elif distance < g['E']:
            phase, steering = '1. LUI - DANH LAI TRAI', math.atan(p.Lc*0.6/p.R)
        elif distance < g['E']+g['F']:
            phase, steering = '2. LUI - DANH LAI PHAI', -math.atan(p.Lc*0.6/p.R)
        else:
            phase, steering = '3. LUI THANG VAO O', 0.0
        self.motion.set_visible(not finished)
        self.car.set_facecolor('#62bc7c' if finished else '#399bd3')
        for wheel, (longitudinal, lateral) in zip(
                self.wheels, ((1, 1), (1, -1), (-1, 1), (-1, -1))):
            wheel_center = center + longitudinal*forward*p.Lc*0.3 + lateral*left*p.Wc*0.5
            wheel.set_xy(car_corners(*wheel_center,
                                      heading+(steering if longitudinal == 1 else 0),
                                      Parameters(Lc=p.Lc*0.16, Wc=p.Wc*0.13)))
        shown = self.ss <= distance
        self.visited.set_data(self.xy[shown, 0], self.xy[shown, 1])
        self.status.set_text(f'SO R | {phase}\n'
                             f'Tien do: {100*distance/g["total"]:5.1f}%\n'
                             f't = {distance/p.speed:5.2f} s\n'
                             f's = {distance:6.2f}\n'
                             f'Con lai = {g["total"]-distance:6.2f}\n'
                             f'x = {x:6.2f} | y = {y:6.2f}'
                             f'\nGoc dau xe = {math.degrees(heading):6.2f} deg\n'
                             f'Goc lai = {math.degrees(steering):5.2f} deg\n'
                             'Mui ten do: huong lui\n'
                             'Banh truoc: goc lai minh hoa')
        if self.slider is not None:
            self._syncing_slider = True
            self.slider.set_val(self.frame)
            self._syncing_slider = False
        return self.car, self.head_line, self.visited, self.status

    def add_controls(self):
        self.fig.subplots_adjust(bottom=0.23)
        self.slider = Slider(self.fig.add_axes([0.15, 0.10, 0.48, 0.03]),
                             'Tung buoc', 0, self.frame_count-1, valinit=self.frame, valstep=1)
        self.pause_button = Button(self.fig.add_axes([0.18, 0.03, 0.17, 0.045]), 'Tam dung / Tiep')
        self.reset_button = Button(self.fig.add_axes([0.40, 0.03, 0.17, 0.045]), 'Chay lai')
        self.slider.on_changed(self.seek)
        self.pause_button.on_clicked(self.toggle_pause)
        self.reset_button.on_clicked(self.restart)
        self.fig.canvas.mpl_connect('key_press_event', self.on_key)
        self.fig.text(0.15, 0.155, 'Space: dung/tiep | Mui ten: tung khung hinh | Home: chay lai', fontsize=9)

    def seek(self, value):
        if not self._syncing_slider:
            self.paused = True
            self.update_frame(value)
            self.fig.canvas.draw_idle()

    def toggle_pause(self, event=None):
        self.paused = not self.paused

    def restart(self, event=None):
        self.update_frame(0)
        self.paused = False
        self.fig.canvas.draw_idle()

    def on_key(self, event):
        if event.key == ' ':
            self.toggle_pause()
        elif event.key in ('left', 'right'):
            self.seek(self.frame + (1 if event.key == 'right' else -1))
        elif event.key == 'home':
            self.restart()

    def tick(self, unused_frame):
        if not self.paused:
            self.update_frame(self.frame+1)
            if self.frame == self.frame_count-1:
                self.paused = True
        return self.car, self.status


def main():
    parser=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--speed',type=float,default=12,help='Toc do (don vi/giay)')
    parser.add_argument('--fps',type=int,default=30)
    parser.add_argument('--save-gif',type=Path,default=None,help='Luu animation GIF')
    parser.add_argument('--save-png',type=Path,default=None,help='Luu hinh quỹ đạo tinh')
    parser.add_argument('--no-show',action='store_true',help='Khong mo cua so matplotlib')
    args=parser.parse_args()
    if args.fps <= 0:
        parser.error('fps phai > 0')
    p=Parameters(speed=args.speed,fps=args.fps)
    g=calculate_geometry(p)
    print('=== SO SANH VOI SO LIEU PDF ===')
    for key in ('Pf_min','D','Ds1_min','N','M','E','F','H'):
        print(f'{key:8s}: {g[key]:.4f}')
    print(f'alpha   : {math.degrees(g["alpha"]):.4f} do')
    print(f'beta    : {math.degrees(g["beta"]):.4f} do')
    print(f'Tong quang duong: {g["total"]:.4f}')
    print('Luu y: Pd = 2 suy ra tu M - N trong PDF, khong co cong thuc Pd rieng.')

    view = ParkingSimulation(p, g)
    fig = view.fig
    if args.save_png:
        view.update_frame(view.frame_count-1)
        args.save_png.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(args.save_png, dpi=170, bbox_inches='tight')
        print(f'PNG: {args.save_png.resolve()}')
    if args.save_gif:
        anim = FuncAnimation(fig, view.update_frame, frames=view.frame_count,
                             init_func=lambda: view.update_frame(0),
                             interval=1000/p.fps, blit=False, repeat=True)
        args.save_gif.parent.mkdir(parents=True, exist_ok=True)
        anim.save(str(args.save_gif), writer=PillowWriter(fps=p.fps))
        print(f'GIF: {args.save_gif.resolve()}')
    if not args.no_show:
        view.update_frame(0)
        view.add_controls()
        view.animation = FuncAnimation(fig, view.tick,
                                       init_func=lambda: view.update_frame(0),
                                       interval=1000/p.fps, blit=False,
                                       cache_frame_data=False)
        plt.show()
    plt.close(fig)

if __name__=='__main__':
    main()
