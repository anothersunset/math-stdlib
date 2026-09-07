# -*- coding: utf-8 -*-
"""多波束测线问题——核心几何模型（问题1~4共用）

坐标与符号约定（与题目图7一致）：
  水平坐标 u 沿“坡度上升方向”（变浅方向）为正；z 轴竖直向下，深度为正。
  海底在垂直于测线的竖直平面内的剖线视为斜率 alpha 的直线：
      D(u) = D0 - u * tan(alpha)          （u>0 一侧变浅）
  换能器位于海面，开角 theta，半开角 phi = theta/2。
  波束在横向竖直平面内以倾角 psi（相对竖直方向）向下发射，
  与海底剖线 z = D0 - u*tan(alpha) 求交得水平半覆盖宽度：
      浅侧（海底上升侧）: xi_s = D * cos(alpha) * sin(phi) / cos(phi - alpha)
      深侧（海底下降侧）: xi_d = D * cos(alpha) * sin(phi) / cos(phi + alpha)
  覆盖宽度（水平投影）W = xi_s + xi_d = D * cos(alpha) * sin(phi)
                            * [1/cos(phi-alpha) + 1/cos(phi+alpha)]
  当海底沿横剖面向 u>0 方向下降（符号相反）时，两侧公式互换；
  统一写成带符号视坡度 gamma（gamma>0 表示沿 +u 变浅）：
      xi_+(u侧) = D * cos(gamma) * sin(phi) / cos(phi - gamma)
      xi_-(反侧) = D * cos(gamma) * sin(phi) / cos(phi + gamma)
"""
import numpy as np

NM = 1852.0  # 1 海里 = 1852 m


def half_widths(D, gamma, phi_deg):
    """带符号视坡度 gamma（rad 传入时用 gamma_rad）下的两侧水平半宽度。
    gamma>0：+u 侧变浅。返回 (xi_plus, xi_minus)，分别为 +u 侧、-u 侧水平半宽度。
    D 可为 ndarray。"""
    phi = np.radians(phi_deg)
    g = np.asarray(gamma, dtype=float)
    D = np.asarray(D, dtype=float)
    xi_plus = D * np.cos(g) * np.sin(phi) / np.cos(phi - g)
    xi_minus = D * np.cos(g) * np.sin(phi) / np.cos(phi + g)
    return xi_plus, xi_minus


def coverage_width(D, gamma_abs, phi_deg):
    """覆盖宽度（水平投影）：D 为测线处水深，gamma_abs 为横剖面视坡度（正值，rad）。"""
    xi_p, xi_m = half_widths(D, gamma_abs, phi_deg)
    return xi_p + xi_m


def width_coefficient(alpha_deg, theta_deg):
    """W/D 比值系数 k = cos(a)*sin(p)*[1/cos(p-a)+1/cos(p+a)]（问题1情形）。"""
    a = np.radians(alpha_deg)
    phi = np.radians(theta_deg / 2.0)
    return (np.cos(a) * np.sin(phi)
            * (1.0 / np.cos(phi - a) + 1.0 / np.cos(phi + a)))


def eta_pointwise(d_spacing, D_local, gamma_abs, phi_deg):
    """逐点重叠率定义：eta(u) = 1 - d / W(D(u))。
    输入局部水深 D_local（可数组），返回对应逐点重叠率。"""
    W = coverage_width(D_local, gamma_abs, phi_deg)
    return 1.0 - d_spacing / W
