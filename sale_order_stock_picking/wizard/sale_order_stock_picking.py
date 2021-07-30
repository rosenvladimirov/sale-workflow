# coding: utf-8
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import models, fields, api, _
from odoo.addons import decimal_precision as dp

import logging
_logger = logging.getLogger(__name__)


class SaleOrderStockPicking(models.TransientModel):
    _name = 'sale.order.stock.picking'
    _description = 'Add extra product to SO and create picking'

    invoicing = fields.Boolean('For Invoicing')
    picking_validate = fields.Boolean('Validate pickings')
    # sale_order_ids = fields.One2many('sale.order', string='Sale orders', compute='_compute_sale_orders')
    line_ids = fields.One2many('sale.order.stock.picking.line',
                               inverse_name='wizard_id',
                               string='Wizard Sale Order Stock Picking')

    # @api.multi
    # def _compute_sale_orders(self):
    #     for record in self:
    #         _logger.info("CONTEXT %s" % self._context)
    #         if self._context.get('active_ids'):
    #             record.sale_order_ids = (4, self._context['active_ids'])
    #         elif self._context.get('active_id'):
    #             record.sale_order_ids = (4, [self._context['active_id']])

    @api.multi
    def create_pickings(self):
        _logger.info("CONTEXT %s" % self._context)
        if self._context.get('active_ids'):
            sales = self.env['sale.order'].browse(self._context['active_ids'])
            for record in sales:
                state = record.state
                if record.state == 'done':
                    record.action_unlock()

                if record.state == 'sale':
                    for line in self.line_ids:
                        record.order_line += record.order_line.new({
                            'product_id': line.product_id.id,
                            'product_uom_qty': line.product_uom_qty,
                            'product_uom': line.product_uom.id,
                            'qty_to_invoice': self.invoicing and line.product_uom_qty or 0,
                            'price_unit': 0.0,
                        })
                        record.order_line[-1].product_id_change()
                    record.action_rebuld_qty()
                    if self.picking_validate:
                        products = self.line_ids.mapped('product_id')
                        for picking in record.picking_ids.filtered(lambda r: r.state in ['draft', 'waiting']):
                            picking.scheduled_date = record.date_order
                            picking.date = record.date_order
                            picking.action_assign()
                            for move_line in picking.self.line_ids.filtered(lambda r: r.product_id.id in products.ids):
                                move_line.qty_done = sum([x.product_uom_qty for x in self.line_ids if x.product_id == move_line.product_id])
                            picking.button_validate()
                            picking.date_done = record.date_order
                            picking.rebuild_account_move()

                if state == 'done':
                    record.action_done()
        return {'type': 'ir.actions.act_window_close'}


class SaleOrderStockPickingLine(models.TransientModel):
    _name = 'sale.order.stock.picking.line'

    wizard_id = fields.Many2one('sale.order.stock.picking', 'Wizard Sale Order Stock Picking', required=True, index=True)
    product_id = fields.Many2one('product.product', 'Product')
    # price_unit = fields.Float('Unit Price', required=True, digits=dp.get_precision('Product Price'), default=0.0)
    product_uom_qty = fields.Float(string='Quantity', digits=dp.get_precision('Product Unit of Measure'), required=True, default=1.0)
    product_uom = fields.Many2one('product.uom', string='Unit of Measure', required=True)

    @api.multi
    @api.onchange('product_id')
    def product_id_change(self):
        if not self.product_id:
            return {'domain': {'product_uom': []}}

        vals = {}
        domain = {'product_uom': [('category_id', '=', self.product_id.uom_id.category_id.id)]}
        if not self.product_uom or (self.product_id.uom_id.id != self.product_uom.id):
            vals['product_uom'] = self.product_id.uom_id
            vals['product_uom_qty'] = 1.0

        self.update(vals)
        return {'domain': domain}
