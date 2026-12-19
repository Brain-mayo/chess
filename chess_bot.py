"""
Chess bot - Random, Greedy, Minimax and Alpha-beta bots
Setup:  pip install chess
Run:    python chess_bot.py
"""

import random
import chess

# How much each piece is worth (the king gets 0 because it can't be captured)
PIECE_VALUES = {
    chess.PAWN: 1,
    chess.KNIGHT: 3,
    chess.BISHOP: 3,
    chess.ROOK: 5,
    chess.QUEEN: 9,
    chess.KING: 0,
}


# ---------------- Level 1: the random bot ----------------
def random_move(board):
    """Pick any legal move. Terrible, but it works!"""
    moves = list(board.legal_moves)
    return random.choice(moves)


# ---------------- Level 2: the greedy bot ----------------
def move_score(board, move):
    """Give a move a score. Higher = better for the bot."""
    score = 0

    # Checkmate beats everything
    board.push(move)                 # try the move
    if board.is_checkmate():
        score += 1000
    board.pop()                      # undo it

    # Reward captures by the value of the piece we take
    if board.is_capture(move):
        captured = board.piece_at(move.to_square)
        if captured:                 # (None for en passant)
            score += PIECE_VALUES[captured.piece_type]
        else:
            score += 1               # en passant takes a pawn

    # Reward promoting a pawn (usually to a queen)
    if move.promotion:
        score += PIECE_VALUES[move.promotion]

    return score


def greedy_move(board):
    """Pick the move with the best score. Ties are broken randomly."""
    moves = list(board.legal_moves)
    random.shuffle(moves)            # so it doesn't play the same game every time
    return max(moves, key=lambda m: move_score(board, m))


# ---------------- Level 3: the minimax bot ----------------

# --- Better evaluation: piece-square tables ---
# Scores are in "centipawns": 100 = one pawn. Using smaller units lets us
# say things like "a knight in the center is worth a tenth of a pawn more".
CENTIPAWNS = {
    chess.PAWN: 100,
    chess.KNIGHT: 320,
    chess.BISHOP: 330,
    chess.ROOK: 500,
    chess.QUEEN: 900,
    chess.KING: 0,
}

# Each table is drawn from WHITE's point of view, like looking at the board:
# the first row is rank 8 (far side), the last row is rank 1 (White's side).
# Positive numbers = good square for that piece, negative = bad square.
PAWN_TABLE = [
     0,  0,  0,  0,  0,  0,  0,  0,
    50, 50, 50, 50, 50, 50, 50, 50,   # about to promote!
    10, 10, 20, 30, 30, 20, 10, 10,
     5,  5, 10, 25, 25, 10,  5,  5,
     0,  0,  0, 20, 20,  0,  0,  0,   # center pawns are good
     5, -5,-10,  0,  0,-10, -5,  5,
     5, 10, 10,-20,-20, 10, 10,  5,   # don't leave d2/e2 at home
     0,  0,  0,  0,  0,  0,  0,  0,
]
KNIGHT_TABLE = [
   -50,-40,-30,-30,-30,-30,-40,-50,
   -40,-20,  0,  0,  0,  0,-20,-40,
   -30,  0, 10, 15, 15, 10,  0,-30,
   -30,  5, 15, 20, 20, 15,  5,-30,   # "a knight on the rim is dim"
   -30,  0, 15, 20, 20, 15,  0,-30,
   -30,  5, 10, 15, 15, 10,  5,-30,
   -40,-20,  0,  5,  5,  0,-20,-40,
   -50,-40,-30,-30,-30,-30,-40,-50,
]
BISHOP_TABLE = [
   -20,-10,-10,-10,-10,-10,-10,-20,
   -10,  0,  0,  0,  0,  0,  0,-10,
   -10,  0,  5, 10, 10,  5,  0,-10,
   -10,  5,  5, 10, 10,  5,  5,-10,
   -10,  0, 10, 10, 10, 10,  0,-10,
   -10, 10, 10, 10, 10, 10, 10,-10,
   -10,  5,  0,  0,  0,  0,  5,-10,
   -20,-10,-10,-10,-10,-10,-10,-20,
]
ROOK_TABLE = [
     0,  0,  0,  0,  0,  0,  0,  0,
     5, 10, 10, 10, 10, 10, 10,  5,   # rook on the 7th rank is strong
    -5,  0,  0,  0,  0,  0,  0, -5,
    -5,  0,  0,  0,  0,  0,  0, -5,
    -5,  0,  0,  0,  0,  0,  0, -5,
    -5,  0,  0,  0,  0,  0,  0, -5,
    -5,  0,  0,  0,  0,  0,  0, -5,
     0,  0,  0,  5,  5,  0,  0,  0,
]
QUEEN_TABLE = [
   -20,-10,-10, -5, -5,-10,-10,-20,
   -10,  0,  0,  0,  0,  0,  0,-10,
   -10,  0,  5,  5,  5,  5,  0,-10,
    -5,  0,  5,  5,  5,  5,  0, -5,
     0,  0,  5,  5,  5,  5,  0, -5,
   -10,  5,  5,  5,  5,  5,  0,-10,
   -10,  0,  5,  0,  0,  0,  0,-10,
   -20,-10,-10, -5, -5,-10,-10,-20,
]
KING_TABLE = [                        # middlegame: hide behind your pawns
   -30,-40,-40,-50,-50,-40,-40,-30,
   -30,-40,-40,-50,-50,-40,-40,-30,
   -30,-40,-40,-50,-50,-40,-40,-30,
   -30,-40,-40,-50,-50,-40,-40,-30,
   -20,-30,-30,-40,-40,-30,-30,-20,
   -10,-20,-20,-20,-20,-20,-20,-10,
    20, 20,  0,  0,  0,  0, 20, 20,
    20, 30, 10,  0,  0, 10, 30, 20,   # castled king = happy king
]
KING_ENDGAME_TABLE = [                # endgame: the king becomes a fighter
   -50,-40,-30,-20,-20,-30,-40,-50,
   -30,-20,-10,  0,  0,-10,-20,-30,
   -30,-10, 20, 30, 30, 20,-10,-30,
   -30,-10, 30, 40, 40, 30,-10,-30,
   -30,-10, 30, 40, 40, 30,-10,-30,
   -30,-10, 20, 30, 30, 20,-10,-30,
   -30,-30,  0,  0,  0,  0,-30,-30,
   -50,-30,-30,-30,-30,-30,-30,-50,
]
TABLES = {
    chess.PAWN: PAWN_TABLE,
    chess.KNIGHT: KNIGHT_TABLE,
    chess.BISHOP: BISHOP_TABLE,
    chess.ROOK: ROOK_TABLE,
    chess.QUEEN: QUEEN_TABLE,
    chess.KING: KING_TABLE,
}


def is_endgame(board):
    """Endgame = no queens left, or very little material besides pawns."""
    no_queens = not board.pieces(chess.QUEEN, chess.WHITE) and not board.pieces(chess.QUEEN, chess.BLACK)
    material = sum(
        CENTIPAWNS[p.piece_type]
        for p in board.piece_map().values()
        if p.piece_type not in (chess.PAWN, chess.KING)
    )
    return no_queens or material <= 1300


def table_index(square, color):
    """
    Find which number in a table belongs to this square.
    The tables are drawn with rank 8 first, so White needs the board
    flipped (square_mirror). For Black, the flipped table lines up as-is.
    """
    return chess.square_mirror(square) if color == chess.WHITE else square


def evaluate(board):
    """
    Score the WHOLE board from White's point of view, in centipawns.
    Positive = good for White, negative = good for Black.
    score = material + where the pieces are standing
    """
    if board.is_checkmate():
        # The side to move has been checkmated
        return -100000 if board.turn == chess.WHITE else 100000
    if board.is_game_over():
        return 0                     # stalemate / draw

    endgame = is_endgame(board)
    score = 0
    for square, piece in board.piece_map().items():
        table = TABLES[piece.piece_type]
        if piece.piece_type == chess.KING and endgame:
            table = KING_ENDGAME_TABLE
        value = CENTIPAWNS[piece.piece_type] + table[table_index(square, piece.color)]
        if piece.color == chess.WHITE:
            score += value
        else:
            score -= value
    return score


def minimax(board, depth, maximizing):
    """
    Look 'depth' moves ahead and return the best score reachable.
    maximizing=True  -> it's White's turn, White wants the HIGHEST score
    maximizing=False -> it's Black's turn, Black wants the LOWEST score
    """
    # Stop searching: we've looked far enough, or the game ended
    if depth == 0 or board.is_game_over():
        return evaluate(board)

    if maximizing:
        best = -float("inf")
        for move in board.legal_moves:
            board.push(move)
            best = max(best, minimax(board, depth - 1, False))
            board.pop()
        return best
    else:
        best = float("inf")
        for move in board.legal_moves:
            board.push(move)
            best = min(best, minimax(board, depth - 1, True))
            board.pop()
        return best


def minimax_move(board, depth=3):
    """Try every move, imagine the best replies, and pick the best result."""
    white_to_move = board.turn == chess.WHITE
    moves = list(board.legal_moves)
    random.shuffle(moves)            # variety when moves are equally good

    best_move = None
    best_score = -float("inf") if white_to_move else float("inf")

    for move in moves:
        board.push(move)
        # After our move it's the opponent's turn
        score = minimax(board, depth - 1, not white_to_move)
        board.pop()

        if white_to_move and score > best_score:
            best_score, best_move = score, move
        elif not white_to_move and score < best_score:
            best_score, best_move = score, move

    return best_move


# ---------------- Level 4: minimax + alpha-beta pruning ----------------
def ordered_moves(board):
    """
    Look at captures first. Good moves found early let alpha-beta
    skip (prune) more of the bad ones, so the search runs faster.
    """
    def priority(move):
        if board.is_capture(move):
            victim = board.piece_at(move.to_square)
            attacker = board.piece_at(move.from_square)
            victim_value = PIECE_VALUES[victim.piece_type] if victim else 1
            # Taking a queen with a pawn is checked before taking a pawn with a queen
            return 10 * victim_value - PIECE_VALUES[attacker.piece_type]
        return -100                  # quiet moves go last
    return sorted(board.legal_moves, key=priority, reverse=True)


def alphabeta(board, depth, alpha, beta, maximizing):
    """
    Same answer as minimax, but faster.
    alpha = the best score White is already guaranteed somewhere else
    beta  = the best score Black is already guaranteed somewhere else
    If a line is already worse than what a player can get elsewhere,
    we stop looking at it - the player would never choose it.
    """
    if depth == 0 or board.is_game_over():
        return evaluate(board)

    if maximizing:
        best = -float("inf")
        for move in ordered_moves(board):
            board.push(move)
            best = max(best, alphabeta(board, depth - 1, alpha, beta, False))
            board.pop()
            alpha = max(alpha, best)
            if alpha >= beta:
                break                # Black would never allow this line - prune!
        return best
    else:
        best = float("inf")
        for move in ordered_moves(board):
            board.push(move)
            best = min(best, alphabeta(board, depth - 1, alpha, beta, True))
            board.pop()
            beta = min(beta, best)
            if alpha >= beta:
                break                # White would never allow this line - prune!
        return best


def alphabeta_move(board, depth=3):
    """Pick the best move using alpha-beta search."""
    white_to_move = board.turn == chess.WHITE
    moves = ordered_moves(board)
    # Shuffle the quiet moves only, so captures still get checked first
    captures = [m for m in moves if board.is_capture(m)]
    quiet = [m for m in moves if not board.is_capture(m)]
    random.shuffle(quiet)

    best_move = None
    alpha, beta = -float("inf"), float("inf")
    for move in captures + quiet:
        board.push(move)
        score = alphabeta(board, depth - 1, alpha, beta, not white_to_move)
        board.pop()
        if white_to_move and (best_move is None or score > alpha):
            alpha, best_move = score, move
        elif not white_to_move and (best_move is None or score < beta):
            beta, best_move = score, move
    return best_move


# ---------------- Playing the game ----------------
def get_human_move(board):
    """Keep asking until the human types a legal move like e4 or Nf3."""
    while True:
        text = input("Your move: ").strip()
        try:
            return board.parse_san(text)   # understands e4, Nf3, O-O, exd5...
        except ValueError:
            print("That's not a legal move, try again (examples: e4, Nf3, O-O).")


def play(bot=alphabeta_move):
    board = chess.Board()
    print("You're White. Type moves like e4, Nf3, O-O.\n")

    while not board.is_game_over():
        print(board, "\n")
        if board.turn == chess.WHITE:
            move = get_human_move(board)
        else:
            move = bot(board)
            print("Bot plays:", board.san(move), "\n")
        board.push(move)

    print(board)
    print("Game over! Result:", board.result())


if __name__ == "__main__":
    play()
