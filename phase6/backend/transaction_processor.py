"""Applies the day's transactions to the users, games and collection."""

from file_format import FileFormat
from records import CollectionEntry, Game, User


class TransactionProcessor:
    """Applies transactions to the in-memory users, games and collection,
    enforcing every Back End constraint.

    A transaction that would break a constraint is skipped and reported as
    ``ERROR: <description> <transaction line>``; processing then continues.
    """

    def __init__(self, users, games, collection):
        """Store the data the transactions will change.

        Args:
            users (dict[str, User]): accounts keyed by username.
            games (list[Game]): games for sale.
            collection (list[CollectionEntry]): owned games.
        """
        self.users = users
        self.games = games
        self.collection = collection
        self.actor_type = ""
        # Every Front End session starts from the files written last night, so the
        # balances it sees are these, plus whatever that same session has done since.
        self.start_of_day_credit = {name: user.credit for name, user in users.items()}
        self.front_end_view = {}
        self.apply_by_code = {
            FileFormat.END_OF_SESSION_CODE: self.apply_end_of_session,
            FileFormat.CREATE_CODE: self.apply_create,
            FileFormat.DELETE_CODE: self.apply_delete,
            FileFormat.SELL_CODE: self.apply_sell,
            FileFormat.BUY_CODE: self.apply_buy,
            FileFormat.REFUND_CODE: self.apply_refund,
            FileFormat.ADD_CREDIT_CODE: self.apply_add_credit,
        }

    def process_sessions(self, sessions):
        """Process every session in the order the Front End wrote them.

        Args:
            sessions (list[Session]): the parsed merged transaction file.
        """
        for session in sessions:
            self.process_session(session)

    def process_session(self, session):
        """Remember who was logged in, then apply each of the session's transactions.

        Args:
            session (Session): one Front End session.
        """
        self.actor_type = session.actor_type
        self.front_end_view = {}
        for transaction in session.transactions:
            self.apply(transaction)

    def apply(self, transaction):
        """Send a transaction to the apply_ method for its code.

        Args:
            transaction (Transaction): the transaction to apply.
        """
        self.apply_by_code[transaction.code](transaction)
        self.track_front_end_view(transaction)

    def front_end_credit(self, username):
        """The credit the current Front End session believes the user has.

        Args:
            username (str): the user to look up.

        Returns:
            float: the start-of-day balance, changed by this session's earlier
            04/05/06 lines (0.0 for a user created today).
        """
        return self.front_end_view.get(username, self.start_of_day_credit.get(username, 0.0))

    def track_front_end_view(self, transaction):
        """Replay a 01/04/05/06 line on the Front End session's view of the balances.

        The Front End recorded the line, so its view changed whether or not the Back End
        accepted it. apply_add_credit needs this view to work out how much was added.

        Args:
            transaction (Transaction): the transaction just applied.
        """
        view = self.front_end_view
        if transaction.code in (FileFormat.CREATE_CODE, FileFormat.ADD_CREDIT_CODE):
            view[transaction.username] = transaction.amount
        elif transaction.code == FileFormat.BUY_CODE:
            view[transaction.buyer] = round(self.front_end_credit(transaction.buyer) - transaction.amount, 2)
            view[transaction.seller] = round(self.front_end_credit(transaction.seller) + transaction.amount, 2)
        elif transaction.code == FileFormat.REFUND_CODE:
            view[transaction.buyer] = round(self.front_end_credit(transaction.buyer) + transaction.amount, 2)
            view[transaction.seller] = round(self.front_end_credit(transaction.seller) - transaction.amount, 2)

    def apply_end_of_session(self, transaction):
        """Do nothing: a 00 line only marks the end of a session.

        Args:
            transaction (Transaction): the 00 transaction.
        """

    def apply_create(self, transaction):
        """Add a new user, unless the name is taken or an Account Manager is creating an admin.

        Args:
            transaction (Transaction): the 01 transaction (username, user_type, amount).
        """
        if transaction.username in self.users:
            self.report_failure("Constraint: username already exists", transaction)
        elif (self.actor_type == FileFormat.ACCOUNT_MANAGER_TYPE
              and transaction.user_type == FileFormat.ADMIN_TYPE):
            self.report_failure("Constraint: account manager cannot create an admin", transaction)
        else:
            self.users[transaction.username] = User(
                transaction.username, transaction.user_type, transaction.amount)

    def apply_delete(self, transaction):
        """Remove a user and their games for sale, unless an Account Manager is deleting an admin.

        Args:
            transaction (Transaction): the 02 transaction (username).
        """
        user = self.users.get(transaction.username)
        if user is None:
            self.report_failure("Constraint: user to delete does not exist", transaction)
        elif (self.actor_type == FileFormat.ACCOUNT_MANAGER_TYPE
              and user.user_type == FileFormat.ADMIN_TYPE):
            self.report_failure("Constraint: account manager cannot delete an admin", transaction)
        else:
            del self.users[transaction.username]
            self.games = [game for game in self.games if game.seller != transaction.username]

    def apply_sell(self, transaction):
        """Add a game to the available games, unless the seller is an Account Manager.

        Args:
            transaction (Transaction): the 03 transaction (game_name, seller, amount).
        """
        seller = self.find_user(transaction.seller, transaction)
        if seller is None:
            return
        if seller.user_type == FileFormat.ACCOUNT_MANAGER_TYPE:
            self.report_failure("Constraint: account manager cannot sell", transaction)
        elif any(game.name == transaction.game_name for game in self.games):
            # Two Front End sessions on the same day can't see each other's new sales.
            self.report_failure("Constraint: game name already exists", transaction)
        else:
            self.games.append(Game(transaction.game_name, transaction.seller, transaction.amount))

    def apply_buy(self, transaction):
        """Move the price from buyer to seller and add the game to the buyer's collection,
        unless the buyer is an Account Manager or can't afford it.

        Args:
            transaction (Transaction): the 04 transaction (game_name, seller, buyer, amount).
        """
        buyer = self.find_user(transaction.buyer, transaction)
        seller = self.find_user(transaction.seller, transaction)
        if buyer is None or seller is None:
            return
        if buyer.user_type == FileFormat.ACCOUNT_MANAGER_TYPE:
            self.report_failure("Constraint: account manager cannot buy", transaction)
        elif any(entry.game_name == transaction.game_name and entry.owner == transaction.buyer
                 for entry in self.collection):
            # The same buyer in two sessions on the same day can buy the same game twice.
            self.report_failure("Constraint: buyer already owns this game", transaction)
        elif self.transfer_credit(buyer, seller, transaction.amount, transaction):
            self.collection.append(CollectionEntry(transaction.game_name, transaction.buyer))

    def apply_refund(self, transaction):
        """Move the refund amount from the seller to the buyer, unless the seller can't afford it.

        Args:
            transaction (Transaction): the 05 transaction (buyer, seller, amount).
        """
        buyer = self.find_user(transaction.buyer, transaction)
        seller = self.find_user(transaction.seller, transaction)
        if buyer is None or seller is None:
            return
        self.transfer_credit(seller, buyer, transaction.amount, transaction)

    def apply_add_credit(self, transaction):
        """Add the credit recorded on a 06 line.

        Front End C writes the user's available credit after the addcredit, as the
        requirements say. That total is based on the balance the session saw, which
        misses changes made by earlier sessions the same day. So the amount added is
        the 06 total minus the session's view, and it is added to the real balance.

        Args:
            transaction (Transaction): the 06 transaction (username, amount = new total).
        """
        added = round(transaction.amount - self.front_end_credit(transaction.username), 2)
        user = self.find_user(transaction.username, transaction)
        if user is None:
            return
        new_credit = round(user.credit + added, 2)
        if new_credit > FileFormat.MAX_CREDIT:
            self.report_failure(f"Constraint: {user.username} would exceed the maximum credit",
                                transaction)
        else:
            user.credit = new_credit

    def find_user(self, username, transaction):
        """Look up a user named by a transaction, logging a failure if they don't exist.

        A user can be missing when an earlier session deleted them the same day.

        Args:
            username (str): the user to find.
            transaction (Transaction): the transaction being applied, for the error message.

        Returns:
            User | None: the user, or None if there is no such account.
        """
        user = self.users.get(username)
        if user is None:
            self.report_failure(f"Constraint: user {username} does not exist", transaction)
        return user

    def transfer_credit(self, payer, payee, amount, transaction):
        """Move an amount between two users, unless the payer's balance would go negative
        or the payee's would go over the maximum credit.

        Balances are rounded to the cent after each move so float error can't build up.

        Args:
            payer (User): the user the money comes from.
            payee (User): the user the money goes to.
            amount (float): the amount to move.
            transaction (Transaction): the transaction being applied, for the error message.

        Returns:
            bool: True if the money moved, False if it was rejected.
        """
        payer_after = round(payer.credit - amount, 2)
        payee_after = round(payee.credit + amount, 2)
        if payer_after < 0:
            self.report_failure(f"Constraint: {payer.username} would have a negative balance",
                                transaction)
            return False
        if payee_after > FileFormat.MAX_CREDIT:
            self.report_failure(f"Constraint: {payee.username} would exceed the maximum credit",
                                transaction)
            return False
        payer.credit = payer_after
        payee.credit = payee_after
        return True

    def report_failure(self, description, transaction):
        """Print a failed-constraint message to the terminal.

        Args:
            description (str): type and description of the failure.
            transaction (Transaction): the transaction that caused it.
        """
        print(f"ERROR: {description} {transaction.line}")
