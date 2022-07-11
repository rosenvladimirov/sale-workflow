# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from collections import defaultdict
from odoo.addons import decimal_precision as dp
from odoo import api, fields, models, _


class StockLandedCost(models.Model):
    _name = 'sale.order.picking.planner'
    _description = 'Sale Order picking planner'
    # _inherit = ['mail.thread', 'mail.activity.mixin']

    sale_order_id = fields.Many2one('sale.order', 'Sale order', required=True, copy=False, ondelete='cascade',
                                    index=True)
    # sale_order_line_id = fields.Many2one('sale.order.line', 'Sale Order Line', copy=False)
    picking_id = fields.Many2one('stock.picking', 'Stock picking', copy=False)
    partner_id = fields.Many2one('res.partner', 'Destination', copy=False)
    confirmation_date = fields.Datetime(string='Confirmation Date', readonly=True, index=True,
                                        help="Date on which the picking is confirmed.", copy=False)
    product_id = fields.Many2one('product.product', 'Product', copy=False)
    quantity = fields.Float('Quantity', default=0.0, digits=dp.get_precision('Product Unit of Measure'), copy=False)
    sale_qty = fields.Float('Sale Quantity', default=0.0, digits=dp.get_precision('Product Unit of Measure'),
                            copy=False)
    real_qty = fields.Float('Quantity done', compute='_compute_real_qty',
                            digits=dp.get_precision('Product Unit of Measure'))
    compare = fields.Char('Compare', compute='_compute_compare',
                          digits=dp.get_precision('Product Unit of Measure'))
    view_toggle = fields.Selection([
        ('standard', _('Standard')),
        ('other', _('Other')),
    ], string='Switch', default='standard')

    @api.multi
    def _compute_real_qty(self):
        for record in self:
            if record.picking_id and record.product_id:
                record.real_qty = sum([x.qty_done for x in record.picking_id.move_line_ids.
                                      filtered(
                    lambda r: r.product_id == record.product_id and r.picking_id.product_id == record.partner_id)])

    @api.multi
    def _compute_compare(self):
        for record in self:
            record.compare = record.real_qty - record.quantity

    @api.multi
    def create_update_planning(self, partner_dest_id=False, sale_line_id=False, picking_id=False, qty=0.0):
        res = self.env['sale.order.picking.planner']
        for record in self:
            if record:
                if partner_dest_id:
                    record.partner_id = partner_dest_id
                if qty != 0.0:
                    record.sale_qty += qty
                res |= record
        if not res:
            partners = partner_dest_id or self.env['res.partner']
            for partner in partners:
                res |= self.env['sale.order.picking.planner'].create({
                    'partner_id': partner.id,
                    'picking_id': picking_id and picking_id.id,
                    'product_id': sale_line_id.product_id.id,
                    'sale_qty': partner == partner_dest_id and sale_line_id.product_uom_qty or 0.0,
                    'sale_order_id': sale_line_id.order_id.id,
                    # 'sale_order_line_id': sale_line_id.id,
                })
        return res
