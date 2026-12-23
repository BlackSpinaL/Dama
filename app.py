import uuid
from threading import RLock
from collections import defaultdict

import streamlit as st

from game_logic import (
    DamasEngine,
    WHITE,
    BLACK,
    piece_color,
    DARK_SQUARE,
)

st.set_page_config(
    page_title="Damas Multiplayer Online",
    page_icon="♟️",
    layout="centered",
)

st.markdown(
    """
    <style>
    div[data-testid="stButton"] > button {
        min-height: 46px;
        padding: 0;
        font-size: 22px;
        line-height: 1;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


class Room:
    def __init__(self, code: str):
        self.code = code
        self.engine = DamasEngine()
        self.players = {}  # token -> WHITE/BLACK
        self.version = 0


class RoomManager:
    """
    Estado global em memória do servidor.
    Protegido por RLock para evitar dessincronização entre sessões.
    """

    def __init__(self):
        self.rooms = {}
        self.lock = RLock()

    def _new_code(self):
        import random
        import string

        while True:
            code = "".join(random.choices(string.ascii_uppercase, k=4))
            if code not in self.rooms:
                return code

    def create_room(self, token: str) -> str:
        with self.lock:
            code = self._new_code()
            room = Room(code)
            room.players[token] = WHITE
            self.rooms[code] = room
            return code

    def join_room(self, code: str, token: str):
        code = (code or "").strip().upper()

        with self.lock:
            room = self.rooms.get(code)
            if room is None:
                return None, "Sala não encontrada."

            if token in room.players:
                return room.players[token], "OK"

            if len(room.players) >= 2:
                return None, "Sala cheia."

            used = set(room.players.values())
            color = BLACK if WHITE in used else WHITE
            room.players[token] = color
            return color, "OK"

    def snapshot(self, code: str, token: str):
        with self.lock:
            room = self.rooms.get(code)
            if room is None:
                return None

            my_color = room.players.get(token)
            if my_color is None:
                return None

            eng = room.engine
            legal = []

            if eng.winner is None and not eng.draw:
                legal = [m.to_dict() for m in eng.legal_moves()]

            return {
                "board": [row[:] for row in eng.board],
                "turn": eng.turn,
                "winner": eng.winner,
                "draw": eng.draw,
                "version": room.version,
                "my_color": my_color,
                "players": list(room.players.values()),
                "legal_moves": legal,
                "status": "waiting" if len(room.players) < 2 else "playing",
            }

    def apply_move(self, code: str, token: str, version: int, path):
        with self.lock:
            room = self.rooms.get(code)
            if room is None:
                return False, "Sala não encontrada."

            color = room.players.get(token)
            if color is None:
                return False, "Você não está nesta sala."

            if room.engine.winner is not None or room.engine.draw:
                return False, "Partida encerrada."

            # Prevenção de clique duplo / estado velho
            if version != room.version:
                return False, "Estado desatualizado. Tente novamente."

            # Prevenção de jogada fora do turno
            if room.engine.turn != color:
                return False, "Não é sua vez."

            try:
                room.engine.apply_move_by_path(path)
            except ValueError as exc:
                return False, str(exc)

            room.version += 1
            return True, "OK"


@st.cache_resource
def get_manager() -> RoomManager:
    return RoomManager()


def apply_and_rerun(manager, room_code, token, version, move):
    path = [tuple(move["start"])] + [tuple(s) for s in move["steps"]]
    ok, msg = manager.apply_move(room_code, token, version, path)

    if ok:
        st.session_state.selected = None
        st.session_state.pending_options = []
        st.rerun()
    else:
        st.error(msg)


def handle_cell_click(r, c, snap, moves_by_start, manager, room_code, token):
    if snap["winner"] is not None or snap["draw"]:
        return

    if snap["my_color"] != snap["turn"]:
        st.toast("Não é sua vez.")
        return

    board = snap["board"]
    piece = board[r][c]
    selected = st.session_state.selected

    # Selecionar peça própria
    if piece is not None and piece_color(piece) == snap["my_color"]:
        if moves_by_start.get((r, c)):
            st.session_state.selected = (r, c)
            st.session_state.pending_options = []
        else:
            st.session_state.selected = None
            st.toast("Essa peça não tem jogada legal. A captura é obrigatória.")
        return

    # Clicar em destino com peça já selecionada
    if selected is not None:
        candidates = [
            m
            for m in moves_by_start.get(tuple(selected), [])
            if tuple(m["steps"][-1]) == (r, c)
        ]

        if len(candidates) == 1:
            apply_and_rerun(
                manager,
                room_code,
                token,
                snap["version"],
                candidates[0],
            )
        elif len(candidates) > 1:
            st.session_state.pending_options = candidates
        else:
            st.session_state.selected = None
    else:
        st.toast("Selecione uma peça sua.")


def cell_label(piece, selected=False, destination=False):
    if piece == "w":
        label = "⚪"
    elif piece == "W":
        label = "♔"
    elif piece == "b":
        label = "⚫"
    elif piece == "B":
        label = "♚"
    else:
        label = "·"

    if selected:
        return "🔸" + label
    if destination:
        return "✅" + label
    return label


@st.fragment(run_every=2)
def render_room(room_code, token):
    manager = get_manager()
    snap = manager.snapshot(room_code, token)

    if snap is None:
        st.error("Sala não encontrada ou você não está nela.")
        return

    version = snap["version"]

    # Ao mudar a versão, limpa seleção antiga
    if st.session_state.get("last_version") != version:
        st.session_state.last_version = version
        st.session_state.selected = None
        st.session_state.pending_options = []

    st.subheader(f"Sala {room_code}")

    if snap["status"] == "waiting":
        st.info("Aguardando o segundo jogador. Compartilhe o código da sala.")
    elif snap["winner"] is not None:
        vencedor = "Brancas" if snap["winner"] == WHITE else "Pretas"
        st.success(f"Vencedor: {vencedor}")
    elif snap["draw"]:
        st.warning("Partida empatada.")
    elif snap["my_color"] != snap["turn"]:
        st.info("Aguardando a jogada do oponente...")
    else:
        st.success("Sua vez!")

    legal = snap["legal_moves"]
    moves_by_start = defaultdict(list)

    for move in legal:
        moves_by_start[tuple(move["start"])].append(move)

    selected = st.session_state.selected
    destinations = set()

    if selected is not None:
        for move in moves_by_start.get(tuple(selected), []):
            destinations.add(tuple(move["steps"][-1]))

    cols = st.columns(8)

    for r in range(8):
        for c in range(8):
            with cols[c]:
                if not DARK_SQUARE(r, c):
                    st.button(
                        "",
                        key=f"light_{r}_{c}",
                        disabled=True,
                        use_container_width=True,
                    )
                else:
                    piece = snap["board"][r][c]
                    is_selected = selected == (r, c)
                    is_destination = (r, c) in destinations
                    label = cell_label(piece, is_selected, is_destination)

                    if st.button(
                        label,
                        key=f"dark_{r}_{c}",
                        use_container_width=True,
                    ):
                        handle_cell_click(
                            r,
                            c,
                            snap,
                            moves_by_start,
                            manager,
                            room_code,
                            token,
                        )
                        st.rerun()

    # Múltiplos caminhos de captura para o mesmo destino
    if st.session_state.pending_options:
        st.write("Há mais de um caminho para essa captura. Escolha:")
        for i, move in enumerate(st.session_state.pending_options):
            caminho = " → ".join(
                f"({r + 1},{c + 1})" for r, c in move["steps"]
            )
            if st.button(
                f"Opção {i + 1}: {caminho}",
                key=f"opt_{i}_{version}",
            ):
                apply_and_rerun(
                    manager,
                    room_code,
                    token,
                    version,
                    move,
                )

    # Lista textual de jogadas legais da peça selecionada
    if selected is not None:
        moves = moves_by_start.get(tuple(selected), [])
        if moves:
            st.caption("Jogadas legais da peça selecionada:")
            for i, move in enumerate(moves):
                tipo = "Captura" if move["is_capture"] else "Movimento"
                caminho = " → ".join(
                    f"({r + 1},{c + 1})" for r, c in move["steps"]
                )
                if st.button(
                    f"{tipo}: {caminho}",
                    key=f"mv_{i}_{version}_{selected[0]}_{selected[1]}",
                ):
                    apply_and_rerun(
                        manager,
                        room_code,
                        token,
                        version,
                        move,
                    )


def main():
    if "token" not in st.session_state:
        st.session_state.token = str(uuid.uuid4())

    if "room" not in st.session_state:
        st.session_state.room = None

    if "selected" not in st.session_state:
        st.session_state.selected = None

    if "pending_options" not in st.session_state:
        st.session_state.pending_options = []

    if "last_version" not in st.session_state:
        st.session_state.last_version = -1

    manager = get_manager()

    st.title("♟️ Damas Multiplayer Online")
    st.caption(
        "Regras oficiais: captura obrigatória, captura múltipla, damas e empates."
    )

    with st.sidebar:
        st.header("Sala")

        if st.session_state.room is None:
            code = st.text_input("Código da sala", max_chars=6).strip().upper()

            if st.button("Criar sala", use_container_width=True):
                new_code = manager.create_room(st.session_state.token)
                st.session_state.room = new_code
                st.session_state.selected = None
                st.session_state.pending_options = []
                st.session_state.last_version = -1
                st.rerun()

            if st.button("Entrar na sala", use_container_width=True):
                color, msg = manager.join_room(code, st.session_state.token)

                if color:
                    st.session_state.room = code
                    st.session_state.selected = None
                    st.session_state.pending_options = []
                    st.session_state.last_version = -1
                    st.rerun()
                else:
                    st.error(msg)

            st.info("Crie uma sala e envie o código para o oponente.")
        else:
            st.write(f"**Código:** `{st.session_state.room}`")

            snap = manager.snapshot(
                st.session_state.room,
                st.session_state.token,
            )

            if snap:
                cor = "Brancas ⚪" if snap["my_color"] == WHITE else "Pretas ⚫"
                st.write(f"**Você joga com:** {cor}")
                st.write(f"**Jogadores:** {len(snap['players'])}/2")

            if st.button("Sair da sala", use_container_width=True):
                st.session_state.room = None
                st.session_state.selected = None
                st.session_state.pending_options = []
                st.session_state.last_version = -1
                st.rerun()

    if st.session_state.room is None:
        st.markdown(
            """
            ### Como jogar
            1. Crie uma sala.
            2. Envie o código para o outro jogador.
            3. O criador joga com as brancas e começa.
            4. A tela atualiza sozinha a cada 2 segundos enquanto você espera.
            """
        )
    else:
        render_room(
            st.session_state.room,
            st.session_state.token,
        )


if __name__ == "__main__":
    main()
