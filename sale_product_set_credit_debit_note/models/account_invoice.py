# coding: utf-8
# Part of Odoo. See LICENSE file for full copyright and licensing details.
from itertools import groupby

from odoo import api, fields, models, _


class AccountInvoice(models.Model):
    _inherit = "account.invoice"

    @api.model
    def _refund_cleanup_lines(self, lines):
        if lines._name == 'account.invoice.line' and lines and len(lines.mapped('product_set_id').ids) > 0:
            inv = lines[0].invoice_id
            # _logger.info("INVOICE REFUND %s:(%s)" % (inv, self._context))
            if inv and self._context.get('single_product_id'):
                result = []
                product = self._context['single_product_id']
                part = inv.partner_id
                if part.lang:
                    product = product.with_context(lang=part.lang)

                if inv.type in ('out_invoice', 'out_refund'):
                    taxes = product.taxes_id
                else:
                    taxes = product.supplier_taxes_id
                # invoice_line_tax_ids = self.fiscal_position_id.map_tax(taxes, product, inv.partner_id)
                accounts = product.product_tmpl_id.get_product_accounts(inv.fiscal_position_id)
                account = accounts['expense']
                if self.type in ('out_invoice', 'out_refund'):
                    account = accounts['income']
                single_amount = self._context['single_amount']
                if inv.amount_untaxed < single_amount:
                    single_amount = inv.amount_untaxed
                # get all data from credit notes
                single_amount_refunds = {}
                single_amounts = 0.0
                extra_single_amounts = 0.0
                groups = []
                if len(inv.refund_invoice_ids.ids) > 0:
                    for group_set, group_sets in groupby(lines.sorted(lambda r: r.product_set_id.id, reverse=True),
                                                      lambda l: l.product_set_id):
                        lines_sets = list(group_sets)
                        for group, group_lines in groupby(sorted(lines_sets, key=lambda r: r.product_id.id, reverse=True),
                                                             lambda l: l.product_id):
                            groups.append("%s-%s" % (group_set.id, group.id))
                    for group_set, group_sets in groupby(inv.mapped('refund_invoice_ids').mapped('invoice_line_ids').
                                                              sorted(lambda r: r.product_set_id.id, reverse=True),
                                                      lambda l: l.product_set_id):
                        lines_sets = list(group_sets)
                        for group, group_lines in groupby(sorted(lines_sets, key=lambda r: r.product_id.id, reverse=True),
                                                             lambda l: l.product_id):
                            if not single_amount_refunds.get(group_set):
                                single_amount_refunds[group_set] = {}
                            single_amount_refunds[group_set][group] = sum([x.price_subtotal for x in group_lines])
                            single_amounts += single_amount_refunds[group_set][group]
                            bundle = "%s-%s" % (group_set.id, group.id)
                            if bundle not in groups:
                                extra_single_amounts = single_amount_refunds[group_set][group]
                # _logger.info("AMOUNTS %s:%s" % (single_amounts, single_amount_refunds))
                if self._context.get('separate_account'):
                    amount_untaxed = inv.amount_untaxed - single_amounts
                    for group_set, group_sets in groupby(lines.sorted(lambda r: r.product_set_id.id, reverse=True),
                                                      lambda l: l.product_set_id):
                        lines_sets = list(group_sets)
                        for group, group_lines in groupby(sorted(lines_sets, key=lambda r: r.product_id.id, reverse=True),
                                                             lambda l: l.product_id):
                            if part.lang:
                                group = group.with_context(lang=part.lang)
                            invoice_line_tax_ids = set([])
                            single_amount_refund = 0.0
                            extra_single_amount = 0.0
                            accounts = set([])
                            for inv_line in group_lines:
                                refund_single_amounts = 0.0
                                if single_amount_refunds.get(group_set) and single_amount_refunds[group_set].get(group):
                                    refund_single_amounts = single_amount_refunds[group_set][group]
                                if extra_single_amounts > 0:
                                    extra_single_amount = extra_single_amounts * (
                                            (inv_line.price_subtotal - refund_single_amounts) / amount_untaxed)
                                single_amount_refund += inv_line.price_subtotal - refund_single_amounts - extra_single_amount
                                invoice_line_tax_ids.update([x.id for x in inv_line.invoice_line_tax_ids])
                                accounts.update([inv_line.account_id])
                            if single_amount_refund <= 0:
                                continue
                            ssingle_amount = single_amount * (single_amount_refund / amount_untaxed)
                            name = group.partner_ref
                            account = accounts and list(accounts)[0] or account
                            if type in ('in_invoice', 'in_refund'):
                                if group.description_purchase:
                                    name += '\n' + group.description_purchase
                            else:
                                if group.description_sale:
                                    name += '\n' + group.description_sale
                            result.append((0, 0, {'product_id': product.id,
                                                  'name': "%s: %s" % (product.name, name),
                                                  'quantity': 1.0,
                                                  'price_unit': ssingle_amount,
                                                  'account_id': account.id,
                                                  'product_set_id': group_set.id,
                                                  'invoice_line_tax_ids': [(6, 0, list(invoice_line_tax_ids))]}))
                else:
                    single_amount -= single_amounts
                    amount_untaxed = inv.amount_untaxed - single_amounts
                    for tax_line in inv.tax_line_ids:
                        for group_set, group_sets in groupby(lines.sorted(lambda r: r.product_set_id.id, reverse=True),
                                                             lambda l: l.product_set_id):
                            group_total = sum([x.price_subtotal for x in group_sets])
                            coef = group_total/amount_untaxed
                            ssingle_amount = coef * single_amount * (tax_line.base / amount_untaxed)
                            invoice_line_tax_ids = [(6, 0, [tax_line.tax_id.id])]
                            result.append((0, 0, {'product_id': product.id,
                                                  'quantity': 1.0,
                                                  'price_unit': ssingle_amount,
                                                  'name': product.name,
                                                  'account_id': account.id,
                                                  'product_set_id': group_set.id,
                                                  'invoice_line_tax_ids': invoice_line_tax_ids}))
                # _logger.info("RESULT %s" % result)
                return result
        return super(AccountInvoice, self)._refund_cleanup_lines(lines)

    @api.multi
    @api.returns('self')
    def refund(self, date_invoice=None, date=None, description=None, journal_id=None):
        new_invoices = super(AccountInvoice, self).refund(date_invoice=date_invoice, date=date, description=description, journal_id=journal_id)
        for inv in new_invoices:
            moves = inv.invoice_line_ids.sorted(lambda r: r.product_set_id.id, reverse=True)
            pset = self.env['product.set'].get_count_product_set(moves)

            if len(inv.invoice_line_ids.mapped('product_set_id').ids):
                for product_set in inv.sets_lines:
                    qty = pset.get(product_set) and pset[product_set] or 1.0
                    unit_price = sum([x.price_subtotal for x in inv.invoice_line_ids.sorted(lambda r: r.product_set_id.id, reverse=True) if x.product_set_id == product_set])/qty
                    self.env['account.invoice.sets'].create({
                        'invoice_id': inv.id,
                        'product_set_id': product_set.id,
                        'quantity': qty,
                        'amount_total': unit_price,
                    })
        return new_invoices
