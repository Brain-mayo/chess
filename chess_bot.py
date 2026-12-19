"""
Chess bot - Random bot, Greedy bot and Minimax bot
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
def evaluate(board):
    """
    Score the WHOLE board from White's point of view.
    Positive = good for White, negative = good for Black.
    """
    if board.is_checkmate():
        # The side to move has been checkmated
        return -10000 if board.turn == chess.WHITE else 10000
    if board.is_game_over():
        return 0                     # stalemate / draw

    score = 0
    for piece in board.piece_map().values():
        value = PIECE_VALUES[piece.piece_type]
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


# ---------------- Playing the game ----------------
def get_human_move(board):
    """Keep asking until the human types a legal move like e4 or Nf3."""
    while True:
        text = input("Your move: ").strip()
        try:
            return board.parse_san(text)   # understands e4, Nf3, O-O, exd5...
        except ValueError:
            print("That's not a legal move, try again (examples: e4, Nf3, O-O).")


def play(bot=minimax_move):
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