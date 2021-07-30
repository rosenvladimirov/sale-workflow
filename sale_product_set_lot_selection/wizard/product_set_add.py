# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import models, fields, api, _

import logging
_logger = logging.getLogger(__name__)


class ProductSetAdd(models.TransientModel):
    _inherit = 'product.set.add'

    block_split = fields.Boolean("Block split rows")

    @api.multi
    @api.onchange('product_set_id')
    def onchange_product_set_id(self):
        for record in self:
            if record.block_split:
                return super(ProductSetAdd, self).onchange_product_set_id()
            else:
                if not record.edit_sets:
                    #rec.set_lines.unlink()
                    values = []
                    for line in record.product_set_id.set_lines:
                        #_logger.info("Line %s:%s" % (line, rec.set_lines))
                        if line.expand_line:
                            qty = 0
                            for count in range(0, int(line.quantity)):
                                qty += 1
                                values.append((0, False, {
                                    'product_tmpl_id': line.product_tmpl_id.id,
                                    'product_id': line.product_id.id,
                                    'quantity': 1.0,
                                    'product_set_id': line.product_set_id.id,
                                    'sequence': line.sequence,
                                    'pricelist_id': self.pricelist_id,
                                    }))
                            if qty != line.quantity:
                                values.append((0, False, {
                                    'product_tmpl_id': line.product_tmpl_id.id,
                                    'product_id': line.product_id.id,
                                    'quantity': line.quantity - qty,
                                    'product_set_id': line.product_set_id.id,
                                    'sequence': line.sequence,
                                    'pricelist_id': self.pricelist_id,
                                    }))
                        else:
                            values.append((0, False, {
                                'product_tmpl_id': line.product_tmpl_id.id,
                                'product_id': line.product_id.id,
                                'quantity': line.quantity,
                                'product_set_id': line.product_set_id.id,
                                'sequence': line.sequence,
                                'pricelist_id': self.pricelist_id,
                            }))
                    #_logger.info("Values %s:%s" % (values, rec.product_set_id.set_lines))
                    record.update({'set_lines': values})
                    self.set_lines.onchange_product_tmpl_id()
                    #self.set_lines.product_id_change()


class ProductSetLine(models.TransientModel):
    _inherit = 'product.set.add.line'

    lot_id = fields.Many2one('stock.production.lot', string='Lot/SN')

    @api.multi
    @api.onchange('product_id')
    def product_id_change(self):
        result = True
        for record in self:
            if self._context.get('force_mode') == 'sale':
                so_id = self._context['active_id']
                if self._context.get('order_id', False):
                    so_id = self._context['order_id']
                order_id = self.env['sale.order'].sudo().browse(so_id)
                if order_id.warehouse_id and record.product_id:
                    location = order_id.warehouse_id.lot_stock_id
                    quants = record.env['stock.quant'].read_group([
                        ('product_id', '=', record.product_id.id),
                        ('location_id', 'child_of', location.id),
                        ('quantity', '>', 0),
                        ('lot_id', '!=', False),
                    ], ['lot_id'], 'lot_id')
                    available_lot_ids = [quant['lot_id'][0] for quant in quants]
                    result = {'domain': {'lot_id': [('id', 'in', available_lot_ids)]}}
                record.lot_id = False
        return result
