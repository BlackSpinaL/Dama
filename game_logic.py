from dataclasses import dataclass

WHITE = "w"
BLACK = "b"
WHITE_KING = "W"
BLACK_KING = "B"

DIRS = ((-1, -1), (-1, 1), (1, -1), (1, 1))


def DARK_SQUARE(r: int, c: int) -> bool:
    """Casas escuras do tabuleiro 8x8."""
    return (r + c) % 2 == 1


def piece_color(piece):
    if piece is None:
        return None
    return WHITE if piece.upper() == "W" else BLACK


@dataclass
class Move:
    start: tuple
    steps: list
    captures: list
    is_capture: bool

    def to_dict(self):
        return {
            "start": list(self.start),
            "steps": [list(s) for s in self.steps],
            "captures": [list(c) for c in self.captures],
            "is_capture": self.is_capture,
        }


class DamasEngine:
    """
    Motor de Damas 8x8 com regras oficiais:
    - 12 peças para cada lado;
    - brancas começam;
    - peças comuns andam apenas para frente;
    - damas andam para frente e para trás;
    - captura obrigatória;
    - peça comum e dama capturam para frente e para trás;
    - captura múltipla obrigatória até finalizar a cadeia;
    - peças capturadas permanecem no tabuleiro até o fim do lance;
    - não é obrigatório escolher a captura que mais captura;
    - promoção apenas se parar na linha de coroação;
    - regras de empate implementadas.
    """

    def __init__(self):
        self.board = [[None for _ in range(8)] for _ in range(8)]

        # Pretas no topo
        for r in range(3):
            for c in range(8):
                if DARK_SQUARE(r, c):
                    self.board[r][c] = BLACK

        # Brancas na base
        for r in range(5, 8):
            for c in range(8):
                if DARK_SQUARE(r, c):
                    self.board[r][c] = WHITE

        self.turn = WHITE
        self.winner = None
        self.draw = False
        self.king_move_counter = 0
        self.ending_counter = 0

    @staticmethod
    def in_bounds(r, c):
        return 0 <= r < 8 and 0 <= c < 8

    @staticmethod
    def is_king(piece):
        return piece in (WHITE_KING, BLACK_KING)

    @staticmethod
    def opponent(color):
        return BLACK if color == WHITE else WHITE

    @staticmethod
    def forward_dir(color):
        return -1 if color == WHITE else 1

    @staticmethod
    def crown_row(color):
        return 0 if color == WHITE else 7

    def legal_moves(self, color=None):
        if self.winner is not None or self.draw:
            return []

        color = color or self.turn

        captures = []
        for r in range(8):
            for c in range(8):
                piece = self.board[r][c]
                if piece is None or piece_color(piece) != color:
                    continue

                sequences = self._capture_sequences(
                    self.board,
                    (r, c),
                    (r, c),
                    piece,
                    set(),
                    [],
                    [],
                )

                for steps, caps in sequences:
                    captures.append(Move((r, c), steps, caps, True))

        # Captura obrigatória
        if captures:
            return captures

        return self._non_capture_moves(color)

    def _non_capture_moves(self, color):
        moves = []

        for r in range(8):
            for c in range(8):
                piece = self.board[r][c]
                if piece is None or piece_color(piece) != color:
                    continue

                if self.is_king(piece):
                    for dr, dc in DIRS:
                        rr, cc = r + dr, c + dc
                        while self.in_bounds(rr, cc) and self.board[rr][cc] is None:
                            moves.append(Move((r, c), [(rr, cc)], [], False))
                            rr += dr
                            cc += dc
                else:
                    dr = self.forward_dir(color)
                    for dc in (-1, 1):
                        rr, cc = r + dr, c + dc
                        if self.in_bounds(rr, cc) and self.board[rr][cc] is None:
                            moves.append(Move((r, c), [(rr, cc)], [], False))

        return moves

    def _capture_sequences(self, board, start, current, piece, captured, steps, caps):
        next_caps = self._next_captures(board, current, piece, captured)

        if not next_caps:
            return [(steps[:], caps[:])] if caps else []

        results = []
        for landing, captured_pos in next_caps:
            results.extend(
                self._capture_sequences(
                    board,
                    start,
                    landing,
                    piece,
                    captured | {captured_pos},
                    steps + [landing],
                    caps + [captured_pos],
                )
            )
        return results

    def _next_captures(self, board, pos, piece, captured):
        r, c = pos
        color = piece_color(piece)
        is_king = self.is_king(piece)
        result = []

        for dr, dc in DIRS:
            if not is_king:
                er, ec = r + dr, c + dc
                lr, lc = r + 2 * dr, c + 2 * dc

                if not (self.in_bounds(er, ec) and self.in_bounds(lr, lc)):
                    continue

                target = board[er][ec]
                if (
                    target is not None
                    and piece_color(target) != color
                    and (er, ec) not in captured
                    and board[lr][lc] is None
                ):
                    result.append(((lr, lc), (er, ec)))
            else:
                er, ec = r + dr, c + dc

                while self.in_bounds(er, ec) and board[er][ec] is None:
                    er += dr
                    ec += dc

                if not self.in_bounds(er, ec):
                    continue

                target = board[er][ec]
                if target is None:
                    continue

                # Peça da mesma cor ou peça já capturada bloqueia
                if piece_color(target) == color or (er, ec) in captured:
                    continue

                # Dama pode pousar em qualquer casa vazia após a peça capturada,
                # desde que não haja outra peça imediatamente depois.
                lr, lc = er + dr, ec + dc
                while self.in_bounds(lr, lc) and board[lr][lc] is None:
                    result.append(((lr, lc), (er, ec)))
                    lr += dr
                    lc += dc

        return result

    def apply_move_by_path(self, path):
        if self.winner is not None or self.draw:
            raise ValueError("Partida encerrada.")

        if not path or len(path) < 2:
            raise ValueError("Jogada inválida.")

        path = [tuple(p) for p in path]
        legal = self.legal_moves()

        chosen = None
        for move in legal:
            if move.start == path[0] and list(move.steps) == path[1:]:
                chosen = move
                break

        if chosen is None:
            raise ValueError("Jogada inválida ou captura obrigatória não respeitada.")

        self._apply(chosen)

    def _apply(self, move: Move):
        sr, sc = move.start
        piece = self.board[sr][sc]
        color = piece_color(piece)
        was_king = self.is_king(piece)

        # Remove capturadas somente depois de completar o lance
        for cr, cc in move.captures:
            self.board[cr][cc] = None

        self.board[sr][sc] = None

        fr, fc = move.steps[-1]
        new_piece = piece

        # Promoção somente se parar na linha de coroação
        if not was_king and fr == self.crown_row(color):
            new_piece = WHITE_KING if color == WHITE else BLACK_KING

        self.board[fr][fc] = new_piece

        # Contador de empate por 20 lances de damas sem captura/peça comum
        if move.is_capture or not was_king:
            self.king_move_counter = 0
        else:
            self.king_move_counter += 1

        # Contador de finais específicos
        if self._is_draw_ending():
            self.ending_counter += 1
        else:
            self.ending_counter = 0

        self.turn = self.opponent(color)

        if self.king_move_counter >= 20 or self.ending_counter >= 5:
            self.draw = True
            return

        if not self._has_any_move(self.turn):
            self.winner = color

    def _has_any_move(self, color):
        return len(self.legal_moves(color)) > 0

    def _is_draw_ending(self):
        counts = {WHITE: [0, 0], BLACK: [0, 0]}

        for row in self.board:
            for piece in row:
                if piece is None:
                    continue
                color = piece_color(piece)
                if self.is_king(piece):
                    counts[color][0] += 1
                else:
                    counts[color][1] += 1

        a = tuple(counts[WHITE])
        b = tuple(counts[BLACK])
        pair = tuple(sorted([a, b]))

        endings = {
            ((1, 0), (1, 0)),  # dama contra dama
            ((1, 0), (1, 1)),  # dama contra dama e pedra
            ((2, 0), (2, 0)),  # 2 damas contra 2 damas
            ((2, 0), (1, 0)),  # 2 damas contra 1 dama
            ((2, 0), (1, 1)),  # 2 damas contra dama e pedra
        }

        return pair in endings
