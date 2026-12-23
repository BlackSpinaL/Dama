import streamlit as st
import threading
import random
import string
from typing import Dict, Any
from game_logic import DamasEngine

st.set_page_config(
    page_title="Damas Preto & Branco - Multiplayer",
    page_icon="🏁",
    layout="centered",
)

# =====================================================================
# 1. GERENCIADOR DE SALAS GLOBAL EM MEMÓRIA (@st.cache_resource)
# =====================================================================
class RoomManager:
    def __init__(self):
        self.rooms: Dict[str, Dict[str, Any]] = {}
        self.lock = threading.Lock()

    def generate_code(self) -> str:
        while True:
            code = "".join(random.choices(string.ascii_uppercase + string.digits, k=5))
            if code not in self.rooms:
                return code

    def create_room(self, player_name: str) -> str:
        with self.lock:
            code = self.generate_code()
            self.rooms[code] = {
                "engine": DamasEngine(),
                "players": {1: player_name, -1: None},
                "lock": threading.Lock(),
            }
            return code

    def join_room(self, code: str, player_name: str) -> tuple[bool, int, str]:
        code = code.strip().upper()
        with self.lock:
            if code not in self.rooms:
                return False, 0, "Sala não encontrada."
            room = self.rooms[code]
            if room["players"][-1] is None:
                room["players"][-1] = player_name
                return True, -1, "Conectado com as Peças Pretas!"
            return False, 0, "Esta sala já está cheia."

    def get_room(self, code: str) -> Dict[str, Any] | None:
        return self.rooms.get(code)

@st.cache_resource
def get_room_manager() -> RoomManager:
    return RoomManager()

manager = get_room_manager()
# =====================================================================
# 2. CSS UNIVERSAL — TABULEIRO VERDE CLÁSSICO + PEÇAS GRANDES (SEM CORTE)
# =====================================================================
st.markdown(
    """
    <style>
    /* Zera o espaço VERTICAL entre as 8 linhas do tabuleiro */
    div[data-testid="stVerticalBlock"]:has(> div[data-testid="stHorizontalBlock"] .white-square) {
        gap: 0px !important;
        max-width: 544px !important;
        margin: 0px auto !important;
        border: 8px solid #2B4232 !important;
        border-radius: 6px !important;
        background-color: #2B4232 !important;
        box-sizing: content-box !important;
    }

    /* Zera espaçamentos e cria a grade perfeita APENAS nas 8 linhas do tabuleiro */
    div[data-testid="stHorizontalBlock"]:has(.white-square) {
        gap: 0px !important;
        margin: 0px !important;
        width: 100% !important;
        max-width: 100% !important;
        display: flex !important;
        flex-wrap: nowrap !important;
        background-color: #4E7A5B !important;
        box-sizing: border-box !important;
    }

    /* Ajusta cada uma das 8 colunas da linha */
    div[data-testid="stHorizontalBlock"]:has(.white-square) > div[data-testid="column"],
    div[data-testid="stHorizontalBlock"]:has(.white-square) > div[data-testid="stColumn"] {
        padding: 0px !important;
        min-width: 12.5% !important;
        width: 12.5% !important;
        flex: 1 1 12.5% !important;
        box-sizing: border-box !important;
    }

    /* Remove margens extras dos wrappers dentro das linhas do tabuleiro */
    div[data-testid="stHorizontalBlock"]:has(.white-square) div[data-testid="stVerticalBlock"],
    div[data-testid="stHorizontalBlock"]:has(.white-square) div[data-testid="stButton"],
    div[data-testid="stHorizontalBlock"]:has(.white-square) div[data-testid="stElementContainer"] {
        gap: 0px !important;
        margin: 0px !important;
        padding: 0px !important;
        width: 100% !important;
    }

    /* Casa Clara (Creme suave) */
    .white-square {
        width: 100% !important;
        height: 68px !important;
        background-color: #EEEDD2 !important;
        box-sizing: border-box !important;
        margin: 0 !important;
        padding: 0 !important;
        display: block !important;
    }

    /* Casa Escura (Verde-torneio — alto contraste para ⚪ e ⚫) */
    div[data-testid="stHorizontalBlock"]:has(.white-square) button {
        width: 100% !important;
        min-width: 100% !important;
        height: 68px !important;
        min-height: 68px !important;
        max-height: 68px !important;
        background: #4E7A5B !important;
        background-color: #4E7A5B !important;
        border-radius: 0px !important;
        border: none !important;
        padding: 0 !important;
        margin: 0 !important;
        opacity: 1 !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        box-shadow: none !important;
        color: #1A1A1A !important;
        overflow: hidden !important;
    }

    /* Casa de destino válido destacada em amarelo/dourado */
    div[data-testid="stHorizontalBlock"]:has(.white-square) button[kind="primary"],
    div[data-testid="stHorizontalBlock"]:has(.white-square) button[data-testid="stBaseButton-primary"] {
        background: radial-gradient(circle, #F1C40F 35%, #C99700 100%) !important;
        border: 2px solid #FFF3B0 !important;
        box-shadow: inset 0 0 12px rgba(255, 255, 255, 0.5) !important;
    }

    /* Hover suave iluminando a casa verde */
    div[data-testid="stHorizontalBlock"]:has(.white-square) button:hover:not(:disabled) {
        background: #5E8E6C !important;
        box-shadow: inset 0 0 10px #FFE066 !important;
    }

    /* Força o tamanho GRANDE das peças em qualquer versão do Streamlit */
    div[data-testid="stHorizontalBlock"]:has(.white-square) button,
    div[data-testid="stHorizontalBlock"]:has(.white-square) button p,
    div[data-testid="stHorizontalBlock"]:has(.white-square) button span,
    div[data-testid="stHorizontalBlock"]:has(.white-square) button div[data-testid="stMarkdownContainer"] p {
        font-size: 44px !important;
        line-height: 1 !important;
        margin: 0 !important;
        padding: 0 !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)
# =====================================================================
# 3. ESTADO LOCAL DA SESSÃO
# =====================================================================
if "room_code" not in st.session_state:
    st.session_state.room_code = None
if "player_side" not in st.session_state:
    st.session_state.player_side = None
if "player_name" not in st.session_state:
    st.session_state.player_name = ""
if "selected_pos" not in st.session_state:
    st.session_state.selected_pos = None
if "feedback_msg" not in st.session_state:
    st.session_state.feedback_msg = ""
    # =====================================================================
# 4. LOBBY DE ACESSO
# =====================================================================
st.title("🏁 Damas Preto & Branco Multiplayer")

if st.session_state.room_code is None:
    st.markdown("Partida online em tempo real seguindo as **Regras Oficiais de Damas**.")
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Criar Nova Mesa")
        name_create = st.text_input("Seu apelido", key="name_create", placeholder="Ex: André")
        if st.button("Criar Mesa (Peças Brancas ⚪)", type="primary", use_container_width=True):
            if name_create.strip():
                code = manager.create_room(name_create.strip())
                st.session_state.room_code = code
                st.session_state.player_side = 1
                st.session_state.player_name = name_create.strip()
                st.rerun()
            else:
                st.warning("Informe seu apelido.")

    with col2:
        st.subheader("Entrar em Mesa")
        name_join = st.text_input("Seu apelido", key="name_join", placeholder="Ex: Ana")
        code_input = st.text_input("Código da Mesa", key="code_input", placeholder="Ex: B4K9P").upper()
        if st.button("Entrar na Mesa (Peças Pretas ⚫)", use_container_width=True):
            if not name_join.strip() or not code_input.strip():
                st.warning("Informe seu apelido e o código da mesa.")
            else:
                ok, side, msg = manager.join_room(code_input, name_join.strip())
                if ok:
                    st.session_state.room_code = code_input.strip()
                    st.session_state.player_side = side
                    st.session_state.player_name = name_join.strip()
                    st.rerun()
                else:
                    st.error(msg)
    st.stop()
    # =====================================================================
# 5. SALA DE JOGO EM TEMPO REAL
# =====================================================================
room = manager.get_room(st.session_state.room_code)
if room is None:
    st.error("A mesa foi encerrada.")
    if st.button("Voltar ao Lobby"):
        st.session_state.room_code = None
        st.rerun()
    st.stop()

top_c1, top_c2 = st.columns([3, 1])
with top_c1:
    st.info(f"🔑 **Código da Mesa:** `{st.session_state.room_code}` — Envie este código ao oponente.")
with top_c2:
    if st.button("Sair da Mesa", use_container_width=True):
        st.session_state.room_code = None
        st.session_state.selected_pos = None
        st.rerun()

def get_piece_display(piece: int, is_selected: bool, is_captured_pending: bool) -> str:
    """Ícones grandes e contrastantes (Brancas vs Pretas) sobre casas verdes."""
    if is_captured_pending:
        return "✖️"
    icons = {
        1: "⚪",      # Pedra Branca
        2: "♔",       # Dama Branca
        -1: "⚫",     # Pedra Preta
        -2: "♚",      # Dama Preta
        0: "\u200b",  # Espaço invisível (mantém o tamanho da casa)
    }
    symbol = icons.get(piece, "\u200b")
    return f"✨{symbol}" if is_selected else symbol

@st.fragment(run_every=2)
def render_game_board():
    engine: DamasEngine = room["engine"]
    my_side: int = st.session_state.player_side
    p1_name = room["players"][1] or "Aguardando..."
    p2_name = room["players"][-1] or "Aguardando oponente..."

    if engine.turn == my_side and engine.must_continue_from is not None:
        st.session_state.selected_pos = engine.must_continue_from

    if engine.turn != my_side:
        st.session_state.selected_pos = None

    # Placar e Indicador de Turno
    score = engine.get_score()
    s1, s2, s3 = st.columns(3)
    s1.metric(f"⚪ Brancas ({p1_name})", f"{score['white']} peças")
    s2.metric(f"⚫ Pretas ({p2_name})", f"{score['black']} peças")

    if room["players"][-1] is None:
        s3.warning("⏳ Aguardando 2º jogador...")
    elif engine.winner == 0:
        s3.info("🤝 EMPATE!")
    elif engine.winner is not None:
        winner_name = room["players"][engine.winner]
        s3.success(f"🏆 Vitória: {winner_name}!")
    elif engine.turn == my_side:
        s3.success("🟢 SUA VEZ")
    else:
        s3.info("⏳ Vez do oponente...")

    if engine.winner == 0 and engine.draw_reason:
        st.warning(engine.draw_reason)

    if st.session_state.feedback_msg:
        st.toast(st.session_state.feedback_msg)
        st.session_state.feedback_msg = ""

    valid_destinations = []
    if engine.turn == my_side and st.session_state.selected_pos is not None:
        sr, sc = st.session_state.selected_pos
        valid_destinations = engine.get_valid_destinations_for_piece(sr, sc)

    # Perspectiva do jogador (grande diagonal escura sempre à esquerda de quem joga)
    row_order = range(8) if my_side == 1 else range(7, -1, -1)
    col_order = range(8) if my_side == 1 else range(7, -1, -1)

    with st.container(border=True):
        for r in row_order:
            cols = st.columns(8)
            for idx, c in enumerate(col_order):
                with cols[idx]:
                    # Casas claras (creme suave)
                    if (r + c) % 2 == 0:
                        st.markdown('<div class="white-square"></div>', unsafe_allow_html=True)
                        continue

                    piece = engine.board[r][c]
                    is_selected = st.session_state.selected_pos == (r, c)
                    is_valid_dest = (r, c) in valid_destinations
                    is_captured_pending = (r, c) in engine.captured_in_chain

                    label = "🟢" if is_valid_dest else get_piece_display(piece, is_selected, is_captured_pending)
                    btn_type = "primary" if is_valid_dest else "secondary"

                    disabled = (
                        room["players"][-1] is None
                        or engine.turn != my_side
                        or engine.winner is not None
                    )

                    if st.button(
                        label,
                        key=f"sq_{r}_{c}_{engine.move_count}",
                        type=btn_type,
                        disabled=disabled,
                        use_container_width=True,
                    ):
                        with room["lock"]:
                            if is_valid_dest and st.session_state.selected_pos is not None:
                                orig_r, orig_c = st.session_state.selected_pos
                                success, msg = engine.make_move(my_side, orig_r, orig_c, r, c)
                                st.session_state.feedback_msg = msg
                                if success:
                                    st.session_state.selected_pos = engine.must_continue_from
                                st.rerun()

                            elif engine.is_player_piece(piece, my_side):
                                if engine.must_continue_from is not None and (r, c) != engine.must_continue_from:
                                    st.session_state.feedback_msg = "Continue a captura múltipla com a mesma peça!"
                                else:
                                    st.session_state.selected_pos = (r, c)
                                st.rerun()

                            else:
                                if engine.must_continue_from is None:
                                    st.session_state.selected_pos = None
                                    st.rerun()

    if engine.winner is not None:
        st.divider()
        if st.button("🔄 Nova Partida (Revanche)", type="primary", use_container_width=True):
            with room["lock"]:
                engine.reset()
                st.session_state.selected_pos = None
                st.rerun()

render_game_board()
