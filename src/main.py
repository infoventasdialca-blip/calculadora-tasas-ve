import asyncio
import flet as ft
from tasas import obtener_todas_las_tasas


def parse_num(texto: str) -> float:
    limpio = (texto or "").strip().replace(",", ".")
    return float(limpio) if limpio else 0.0


async def main(page: ft.Page):
    page.title = "Calculadora Tasas VE"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.TEAL)
    page.padding = 0

    clipboard = ft.Clipboard()

    estado = {
        "tasas": {
            "bcv_usd": 0.0,
            "bcv_eur": 0.0,
            "paralelo_usd": 0.0,
            "paralelo_eur": 0.0,
            "binance_usdt": 0.0,
            "hora": "--:--:--",
        },
        "tasa_seleccionada": "bcv_usd",
        "ultimo_editado": "divisa",
    }

    nombres_tasas = {
        "bcv_usd": "Dólar BCV",
        "bcv_eur": "Euro BCV",
        "paralelo_usd": "Dólar Paralelo",
        "paralelo_eur": "Euro Paralelo",
        "binance_usdt": "Binance USDT",
        "manual": "Personalizada",
    }

    def es_oscuro() -> bool:
        return page.theme_mode == ft.ThemeMode.DARK

    def avisar(msg: str, color=None):
        page.show_dialog(ft.SnackBar(content=ft.Text(msg), bgcolor=color))

    # --- CONTROLES ---
    lbl_estado = ft.Text("Cargando tasas en vivo...", size=12, color=ft.Colors.GREY_700)

    dd_tasa = ft.Dropdown(
        label="Tasa activa para calcular",
        value="bcv_usd",
        expand=True,
        options=[ft.DropdownOption(key=k, text=v) for k, v in nombres_tasas.items()],
    )
    tf_tasa_activa = ft.TextField(
        label="Valor de tasa (Bs)",
        value="0.00",
        keyboard_type=ft.KeyboardType.NUMBER,
        width=145,
    )
    tf_divisa = ft.TextField(
        label="Monto en Divisa ($ / € / USDT)",
        value="1",
        keyboard_type=ft.KeyboardType.NUMBER,
        expand=True,
    )
    tf_bs = ft.TextField(
        label="Monto en Bolívares (Bs.)",
        value="0.00",
        keyboard_type=ft.KeyboardType.NUMBER,
        expand=True,
    )

    grid_tarjetas = ft.Column(spacing=8)
    tabla_comparativa = ft.Column(spacing=6)
    cont_comparativa = ft.Container(
        padding=ft.Padding.all(12),
        bgcolor=ft.Colors.GREY_100,
        border=ft.Border.all(1, ft.Colors.GREY_300),
        border_radius=ft.BorderRadius.all(12),
        content=tabla_comparativa,
    )

    def calcular_conversion():
        try:
            tasa = parse_num(tf_tasa_activa.value)
        except ValueError:
            tasa = 0.0

        try:
            if estado["ultimo_editado"] == "divisa":
                div_val = parse_num(tf_divisa.value)
                tf_bs.value = f"{div_val * tasa:.2f}" if tasa > 0 else "0.00"
            else:
                bs_val = parse_num(tf_bs.value)
                tf_divisa.value = f"{bs_val / tasa:.2f}" if tasa > 0 else "0.00"
        except ValueError:
            pass

        actualizar_comparativa()

    def actualizar_comparativa():
        tabla_comparativa.controls.clear()
        t = estado["tasas"]
        try:
            div_val = parse_num(tf_divisa.value)
            bs_val = parse_num(tf_bs.value)
        except ValueError:
            return

        if estado["ultimo_editado"] == "divisa":
            tabla_comparativa.controls.append(
                ft.Text(f"Equivalente de {div_val:,.2f} en todas las tasas:", size=13, weight=ft.FontWeight.BOLD)
            )
            for clave in ("bcv_usd", "bcv_eur", "paralelo_usd", "paralelo_eur", "binance_usdt"):
                val = t.get(clave, 0.0)
                if val > 0:
                    tabla_comparativa.controls.append(
                        ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Text(f"{nombres_tasas[clave]} ({val:,.2f})", size=13),
                                ft.Text(f"Bs. {div_val * val:,.2f}", weight=ft.FontWeight.BOLD, size=13),
                            ],
                        )
                    )
        else:
            tabla_comparativa.controls.append(
                ft.Text(f"Equivalente de Bs. {bs_val:,.2f} en cada divisa:", size=13, weight=ft.FontWeight.BOLD)
            )
            for clave in ("bcv_usd", "bcv_eur", "paralelo_usd", "paralelo_eur", "binance_usdt"):
                val = t.get(clave, 0.0)
                if val > 0:
                    simbolo = "€" if "eur" in clave else "$"
                    tabla_comparativa.controls.append(
                        ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Text(f"{nombres_tasas[clave]} ({val:,.2f})", size=13),
                                ft.Text(f"{simbolo} {bs_val / val:,.2f}", weight=ft.FontWeight.BOLD, size=13),
                            ],
                        )
                    )

    def seleccionar_tasa(clave: str):
        estado["tasa_seleccionada"] = clave
        dd_tasa.value = clave
        if clave != "manual":
            val = estado["tasas"].get(clave, 0.0)
            tf_tasa_activa.value = f"{val:.2f}"
        renderizar_tarjetas()
        calcular_conversion()
        page.update()

    def on_divisa_change(e):
        estado["ultimo_editado"] = "divisa"
        calcular_conversion()
        page.update()

    def on_bs_change(e):
        estado["ultimo_editado"] = "bs"
        calcular_conversion()
        page.update()

    def on_tasa_manual_change(e):
        dd_tasa.value = "manual"
        estado["tasa_seleccionada"] = "manual"
        renderizar_tarjetas()
        calcular_conversion()
        page.update()

    def on_dropdown_select(e):
        seleccionar_tasa(e.control.value)

    tf_divisa.on_change = on_divisa_change
    tf_bs.on_change = on_bs_change
    tf_tasa_activa.on_change = on_tasa_manual_change
    dd_tasa.on_select = on_dropdown_select

    def crear_tarjeta_tasa(clave: str, titulo: str, valor: float, brecha_vs_bcv: str = ""):
        activa = estado["tasa_seleccionada"] == clave
        oscuro = es_oscuro()

        if oscuro:
            fondo = ft.Colors.TEAL_900 if activa else ft.Colors.GREY_900
            borde_color = ft.Colors.TEAL_400 if activa else ft.Colors.GREY_700
            color_titulo = ft.Colors.GREY_300
            color_valor = ft.Colors.TEAL_200 if valor > 0 else ft.Colors.GREY_500
            color_brecha = ft.Colors.ORANGE_300
        else:
            fondo = ft.Colors.TEAL_50 if activa else ft.Colors.GREY_50
            borde_color = ft.Colors.TEAL_700 if activa else ft.Colors.GREY_300
            color_titulo = ft.Colors.GREY_700
            color_valor = ft.Colors.TEAL_900 if valor > 0 else ft.Colors.GREY_500
            color_brecha = ft.Colors.ORANGE_800

        return ft.Container(
            expand=True,
            padding=ft.Padding.all(10),
            bgcolor=fondo,
            border=ft.Border.all(2 if activa else 1, borde_color),
            border_radius=ft.BorderRadius.all(12),
            on_click=lambda _, c=clave: seleccionar_tasa(c),
            content=ft.Column(
                spacing=2,
                controls=[
                    ft.Text(titulo, size=12, color=color_titulo, weight=ft.FontWeight.W_600),
                    ft.Text(
                        f"Bs. {valor:,.2f}" if valor > 0 else "No disp.",
                        size=17,
                        weight=ft.FontWeight.BOLD,
                        color=color_valor,
                    ),
                    ft.Text(brecha_vs_bcv, size=10, color=color_brecha) if brecha_vs_bcv else ft.Container(),
                ],
            ),
        )

    def renderizar_tarjetas():
        t = estado["tasas"]
        bcv_u = t["bcv_usd"]

        def brecha_txt(val):
            if bcv_u > 0 and val > 0:
                pct = ((val - bcv_u) / bcv_u) * 100
                return f"Brecha vs BCV: {pct:+.1f}%"
            return ""

        grid_tarjetas.controls = [
            ft.Row(
                spacing=8,
                controls=[
                    crear_tarjeta_tasa("bcv_usd", "Dólar BCV", t["bcv_usd"]),
                    crear_tarjeta_tasa("bcv_eur", "Euro BCV", t["bcv_eur"]),
                ],
            ),
            ft.Row(
                spacing=8,
                controls=[
                    crear_tarjeta_tasa("paralelo_usd", "Dólar Paralelo", t["paralelo_usd"], brecha_txt(t["paralelo_usd"])),
                    crear_tarjeta_tasa("paralelo_eur", "Euro Paralelo", t["paralelo_eur"]),
                ],
            ),
            ft.Row(
                spacing=8,
                controls=[
                    crear_tarjeta_tasa("binance_usdt", "Binance P2P (USDT)", t["binance_usdt"], brecha_txt(t["binance_usdt"])),
                ],
            ),
        ]

    btn_tema = ft.IconButton(
        icon=ft.Icons.DARK_MODE,
        tooltip="Modo claro / oscuro",
    )

    def alternar_tema(e):
        if es_oscuro():
            page.theme_mode = ft.ThemeMode.LIGHT
            btn_tema.icon = ft.Icons.DARK_MODE
            lbl_estado.color = ft.Colors.GREY_700
            cont_comparativa.bgcolor = ft.Colors.GREY_100
            cont_comparativa.border = ft.Border.all(1, ft.Colors.GREY_300)
        else:
            page.theme_mode = ft.ThemeMode.DARK
            btn_tema.icon = ft.Icons.LIGHT_MODE
            lbl_estado.color = ft.Colors.GREY_400
            cont_comparativa.bgcolor = ft.Colors.GREY_900
            cont_comparativa.border = ft.Border.all(1, ft.Colors.GREY_800)

        renderizar_tarjetas()
        page.update()

    btn_tema.on_click = alternar_tema

    async def cargar_tasas(e=None):
        lbl_estado.value = "Consultando tasas en vivo..."
        page.update()
        datos = await asyncio.to_thread(obtener_todas_las_tasas)
        if datos["ok"]:
            estado["tasas"] = datos
            lbl_estado.value = f"Actualizado: {datos['hora']} (Toca una tarjeta)"
            if estado["tasa_seleccionada"] != "manual":
                val = datos.get(estado["tasa_seleccionada"], 0.0)
                if val > 0:
                    tf_tasa_activa.value = f"{val:.2f}"
            renderizar_tarjetas()
            calcular_conversion()
            if e is not None:
                avisar("Tasas actualizadas correctamente", ft.Colors.GREEN_700)
        else:
            lbl_estado.value = "Sin conexión. Usa una tasa manual."
            renderizar_tarjetas()
            if e is not None:
                avisar("No se pudieron consultar las tasas. Revisa tu internet.", ft.Colors.ORANGE_700)
        page.update()

    async def copiar_bs_coma(e):
        try:
            val = parse_num(tf_bs.value)
            txt = f"{val:.2f}".replace(".", ",")
            await clipboard.set(txt)
            avisar(f"Copiado para banco (coma): {txt}", ft.Colors.TEAL_700)
        except ValueError:
            avisar("Ingresa un monto válido en Bs.", ft.Colors.ORANGE_700)

    async def copiar_bs_punto(e):
        try:
            val = parse_num(tf_bs.value)
            txt = f"{val:.2f}"
            await clipboard.set(txt)
            avisar(f"Copiado (punto): {txt}", ft.Colors.TEAL_700)
        except ValueError:
            avisar("Ingresa un monto válido en Bs.", ft.Colors.ORANGE_700)

    async def copiar_detalle(e):
        tasa_nom = nombres_tasas.get(estado["tasa_seleccionada"], "Tasa")
        txt = f"{tf_divisa.value} ({tasa_nom} @ {tf_tasa_activa.value}) = Bs. {tf_bs.value}"
        await clipboard.set(txt)
        avisar(f"Detalle copiado: {txt}", ft.Colors.TEAL_700)

    def limpiar_campos(e):
        estado["ultimo_editado"] = "divisa"
        tf_divisa.value = ""
        tf_bs.value = ""
        tabla_comparativa.controls.clear()
        page.update()

    renderizar_tarjetas()

    contenido = ft.Column(
        scroll=ft.ScrollMode.AUTO,
        expand=True,
        spacing=12,
        controls=[
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Column([ft.Text("Tasas Venezuela", size=20, weight=ft.FontWeight.BOLD), lbl_estado], spacing=2),
                    ft.Row(
                        spacing=2,
                        controls=[
                            btn_tema,
                            ft.Button(content="Actualizar", icon=ft.Icons.REFRESH, on_click=cargar_tasas),
                        ],
                    ),
                ],
            ),
            grid_tarjetas,
            ft.Divider(),
            ft.Text("Calculadora Rápida", size=16, weight=ft.FontWeight.BOLD),
            ft.Row([dd_tasa, tf_tasa_activa], spacing=8),
            ft.Row([tf_divisa, tf_bs], spacing=8),
            ft.Row(
                spacing=8,
                controls=[
                    ft.Button(content="Copiar Bs (coma)", icon=ft.Icons.COPY, expand=True, on_click=copiar_bs_coma),
                    ft.Button(content="Copiar Bs (punto)", icon=ft.Icons.COPY, expand=True, on_click=copiar_bs_punto),
                ],
            ),
            ft.Row(
                spacing=8,
                controls=[
                    ft.OutlinedButton(content="Copiar detalle (WhatsApp)", icon=ft.Icons.SHARE, expand=True, on_click=copiar_detalle),
                    ft.OutlinedButton(content="Limpiar", icon=ft.Icons.CLEAR, on_click=limpiar_campos),
                ],
            ),
            cont_comparativa,
        ],
    )

    page.add(ft.SafeArea(expand=True, content=ft.Container(padding=ft.Padding.all(14), content=contenido)))
    page.run_task(cargar_tasas)


if __name__ == "__main__":
    ft.run(main)