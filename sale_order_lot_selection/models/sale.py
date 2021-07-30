from odoo import api, fields, models


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    lot_id = fields.Many2one(
        'stock.production.lot', 'Lot', copy=False)

    @api.multi
    @api.onchange('product_id')
    def product_id_change(self):
        result = super(SaleOrderLine, self).product_id_change()
        for record in self:
            available_lot_ids = []
            if record.order_id.warehouse_id and record.product_id:
                location = record.order_id.warehouse_id.lot_stock_id
                quants = record.env['stock.quant'].read_group([
                    ('product_id', '=', record.product_id.id),
                    ('location_id', 'child_of', location.id),
                    ('quantity', '>', 0),
                    ('lot_id', '!=', False),
                ], ['lot_id'], 'lot_id')
                available_lot_ids = [quant['lot_id'][0] for quant in quants]
                result.update({'domain': {'lot_id': [('id', 'in', available_lot_ids)]}})
            if record.lot_id and record.lot_id.id not in available_lot_ids:
                record.lot_id = False
        return result
