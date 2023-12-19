#  Part of Odoo. See LICENSE file for full copyright and licensing details.
import logging

from odoo import api, fields, models, _

_logger = logging.getLogger(__name__)


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    product_set_id = fields.Many2one('product.set', string='Product set')
    product_set_line_id = fields.Many2one('product.set.line', string='Product set line')

    # display_type = fields.Selection(selection_add=[
    #     ('product_set', 'Product set'),
    # ])

    @api.model_create_multi
    def create(self, vals_list):
        inx = None
        order_id = False
        sequence = 0
        for sequence_inx, vals in enumerate(vals_list):
            order_id = self.env['sale.order'].search([('id', '=', vals['order_id'])], limit=1)
            if order_id.order_line:
                sequence = order_id.order_line[-1].sequence
                vals.update({'sequence': sequence + 2 + sequence_inx})
                product_set_id = order_id.order_line[-1].product_set_id
                if product_set_id:
                    product_ids = product_set_id.set_line_ids
                    if vals.get('product_id') in product_ids.mapped('product_id').ids:
                        vals.update({
                            'product_set_id': product_set_id.id,
                            'product_set_line_id': product_ids.mapped('product_id').
                            filtered(lambda p: p.id == vals.get('product_id')).id,
                        })
                    elif vals.get('product_id') and inx is None:
                        inx = sequence_inx
        if inx is not None:
            vals_list.insert(inx, {
                'display_type': 'line_section',
                'name': 'Uncategorized',
                'order_id': order_id.id,
                'sequence': sequence + inx,
            })
        # _logger.info(f'CREATE {self}:{vals_list}{sequence}:{inx}')
        return super().create(vals_list)
