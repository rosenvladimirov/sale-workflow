# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _
from odoo.addons.stock_account.models.stock import StockMove as stockmove

import logging

_logger = logging.getLogger(__name__)


class StockMove(models.Model):
    _inherit = "stock.move"

    def _account_entry_move(self):
        # _logger.info("DROP SHIPPING %s(%s:%s)" % (self.company_id.anglo_saxon_accounting, self._is_dropshipped(), self._is_dropshipped_returned()))
        if not self.company_id.anglo_saxon_accounting and (self._is_dropshipped() or self._is_dropshipped_returned()):
            location_from = self.location_id
            location_to = self.location_dest_id
            company_from = self.mapped('move_line_ids.location_id.company_id')
            company_to = self.mapped('move_line_ids.location_dest_id.company_id')

            journal_id, acc_src, acc_dest, acc_valuation = self._get_accounting_data_for_valuation()
            if location_from and location_from.usage == 'customer':  # goods returned from customer
                self.with_context(force_company=company_to.id, forced_quantity=-self.product_qty)._create_account_move_line(acc_dest, acc_valuation, journal_id)
            else:
                self.with_context(force_company=company_to.id, forced_quantity=-self.product_qty)._create_account_move_line(acc_src, acc_valuation, journal_id)
            if location_to and location_to.usage == 'supplier':  # goods returned to supplier
                self.with_context(force_company=company_from.id, forced_quantity=abs(self.product_qty))._create_account_move_line(acc_valuation, acc_src, journal_id)
            else:
                self.with_context(force_company=company_from.id, forced_quantity=abs(self.product_qty))._create_account_move_line(acc_valuation, acc_dest, journal_id)
        else:
            super(StockMove, self)._account_entry_move()

    def _create_account_move_line(self, credit_account_id, debit_account_id, journal_id):
        self.ensure_one()
        AccountMove = self.env['account.move']
        quantity = self.env.context.get('forced_quantity', self.product_qty)
        if not (self._is_dropshipped() or self._is_dropshipped_returned()):
            quantity = quantity if self._is_in() else -1 * quantity
        elif self._is_dropshipped() or self._is_dropshipped_returned():
            quantity = -1 * quantity

        # Make an informative `ref` on the created account move to differentiate between classic
        # movements, vacuum and edition of past moves.
        ref = self.picking_id.name
        if self.env.context.get('force_valuation_amount'):
            if self.env.context.get('forced_quantity') == 0:
                ref = 'Revaluation of %s (negative inventory)' % ref
            elif self.env.context.get('forced_quantity') is not None:
                ref = 'Correction of %s (modification of past move)' % ref

        move_lines = self.with_context(forced_ref=ref)._prepare_account_move_line(quantity, abs(self.value), credit_account_id, debit_account_id)
        if move_lines:
            date = self._context.get('force_period_date', fields.Date.context_today(self))
            new_account_move = AccountMove.sudo().create({
                'journal_id': journal_id,
                'line_ids': move_lines,
                'date': date,
                'ref': ref,
                'stock_move_id': self.id,
            })
            new_account_move.post()


stockmove._create_account_move_line = StockMove._create_account_move_line
